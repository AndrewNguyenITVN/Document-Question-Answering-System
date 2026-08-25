from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from .colpali_runtime import ColPaliRuntime
from .config import COLPALI_ADAPTER, COLPALI_BACKBONE, DATASET_ROOT, EMBEDDINGS_ROOT, OUTPUTS_ROOT, PAGES_ROOT, READER_MODEL
from .dataset import MMLongBenchDoc, select_smoke_samples
from .gpu import peak_vram_mb
from .io_utils import read_ids, read_jsonl, write_jsonl
from .metrics import retrieval_metrics
from .pages import page_image_path, render_pdf
from .reader import QwenReader
from .answer_eval import run_local_extraction
from .audited_eval import write_audited_metrics
from .oracle import generate_oracle
from .oracle_eval import compare_oracle, compare_readers, compare_resolutions
from .openai_eval import OFFICIAL_EXTRACTION_PROMPT, run_openai_extraction


def dataset(args) -> MMLongBenchDoc:
    return MMLongBenchDoc(Path(args.dataset_root))


def cmd_validate(args):
    ds = dataset(args)
    missing = [s.doc_id for s in ds.samples if not (ds.documents_dir / s.doc_id).is_file()]
    result = {"samples": len(ds.samples), "documents": len({s.doc_id for s in ds.samples}), "missing_pdfs": sorted(set(missing)), "page_index_convention": "zero-based PDF page index"}
    print(json.dumps(result, indent=2))
    if missing:
        raise SystemExit(1)


def cmd_select(args):
    ds = dataset(args)
    selected = select_smoke_samples(ds.samples, args.count, args.seed)
    payload = {"seed": args.seed, "count": args.count, "sample_ids": [s.sample_id for s in selected], "doc_ids": list(dict.fromkeys(s.doc_id for s in selected))}
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


def selected_samples(args):
    ds = dataset(args)
    if args.sample_ids:
        samples = ds.select(read_ids(Path(args.sample_ids)))
    elif args.doc_id:
        samples = [s for s in ds.samples if s.doc_id == args.doc_id]
    else:
        raise ValueError("Provide --sample-ids or --doc-id")
    return ds, samples


def cmd_render(args):
    ds, samples = selected_samples(args)
    for doc_id in dict.fromkeys(s.doc_id for s in samples):
        meta = render_pdf(ds.pdf_path(doc_id), doc_id, Path(args.pages_root), args.dpi, args.force)
        print(json.dumps({"doc_id": doc_id, "number_of_pages": meta["number_of_pages"]}))


def colpali(args) -> ColPaliRuntime:
    return ColPaliRuntime(args.colpali_backbone, args.colpali_adapter)


def cmd_embed(args):
    _, samples = selected_samples(args)
    runtime = colpali(args)
    for doc_id in dict.fromkeys(s.doc_id for s in samples):
        meta = runtime.embed_document(doc_id, Path(args.pages_root), Path(args.embeddings_root), args.batch_size, args.force)
        print(json.dumps(meta, indent=2))


def base_row(sample) -> dict:
    return {"sample_id": sample.sample_id, "doc_id": sample.doc_id, "question": sample.question, "gold_answer": sample.answer, "gold_pages": sample.evidence_pages, "evidence_sources": sample.evidence_sources}


def cmd_retrieve(args):
    ds, samples = selected_samples(args)
    runtime = colpali(args)
    rows = []
    for sample in samples:
        results, elapsed = runtime.retrieve(sample.question, sample.doc_id, Path(args.pages_root), Path(args.embeddings_root), args.top_k)
        for result in results:
            expected = page_image_path(result["doc_id"], result["page_idx"], Path(args.pages_root))
            if Path(result["image_path"]) != expected:
                raise AssertionError("Retrieved page does not map to expected PNG")
        row = base_row(sample)
        row.update({"retrieved_pages": [r["page_idx"] for r in results], "retrieval_scores": [r["score"] for r in results], "retrieval_results": results, "prediction": "", "retrieval_ms": elapsed, "generation_ms": 0.0, "peak_vram_mb": peak_vram_mb()})
        rows.append(row)
        print(json.dumps({"sample_id": sample.sample_id, "retrieved_pages": row["retrieved_pages"]}))
    write_jsonl(Path(args.output), rows)


def cmd_generate(args):
    rows = read_jsonl(Path(args.input))[: args.limit]
    reader = QwenReader(args.reader_model, args.max_pixels)
    completed = []
    for row in rows:
        image_paths = [r["image_path"] for r in row["retrieval_results"][:args.top_k]]
        prediction, elapsed, peak = reader.answer(row["question"], image_paths, args.max_new_tokens)
        row.update({"prediction": prediction, "generation_ms": elapsed, "peak_vram_mb": max(float(row.get("peak_vram_mb", 0)), peak)})
        print(json.dumps({"sample_id": row["sample_id"], "prediction": prediction}, ensure_ascii=False))
        completed.append(row)
        # Persist after every QA so an interrupted long smoke test is auditable.
        write_jsonl(Path(args.output), completed)


def cmd_evaluate(args):
    rows = read_jsonl(Path(args.input))
    result = retrieval_metrics(rows)
    result.update({
        "average_retrieval_ms": statistics.fmean(float(r.get("retrieval_ms", 0)) for r in rows) if rows else 0.0,
        "average_generation_ms": statistics.fmean(float(r.get("generation_ms", 0)) for r in rows) if rows else 0.0,
        "peak_vram_mb": max((float(r.get("peak_vram_mb", 0)) for r in rows), default=0.0),
        "failures": sum(bool(r.get("error")) for r in rows),
        "oom_failures": sum("out of memory" in str(r.get("error", "")).lower() for r in rows),
    })
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


def cmd_extract_local(args):
    run_local_extraction(Path(args.input), Path(args.output), args.model, args.max_new_tokens)


def cmd_extract_openai(args):
    run_openai_extraction(
        Path(args.input),
        Path(args.output),
        args.model,
        Path(args.prompt),
        args.max_attempts,
        args.limit,
        args.force,
    )


def cmd_evaluate_audited(args):
    write_audited_metrics(
        Path(args.input),
        Path(args.registry),
        Path(args.dataset_root),
        Path(args.output),
        args.prediction_field,
    )


def cmd_generate_oracle(args):
    selected_ids = set(read_ids(Path(args.sample_ids))) if args.sample_ids else None
    generate_oracle(
        Path(args.dataset_root),
        Path(args.registry),
        Path(args.pages_root),
        Path(args.output),
        Path(args.population_output),
        args.reader_model,
        args.visual_tokens_per_page,
        args.max_new_tokens,
        selected_ids,
        args.require_all_cuda,
    )


def cmd_compare_oracle(args):
    compare_oracle(
        Path(args.b1_input),
        Path(args.oracle_input),
        Path(args.registry),
        Path(args.dataset_root),
        Path(args.output),
        args.prediction_field,
    )


def cmd_compare_resolutions(args):
    compare_resolutions(
        {512: Path(args.input_512), 768: Path(args.input_768), 1024: Path(args.input_1024)},
        Path(args.sample_ids),
        Path(args.dataset_root),
        Path(args.output),
    )


def cmd_compare_readers(args):
    compare_readers(
        Path(args.reader_3b_input),
        Path(args.reader_7b_input),
        Path(args.reader_3b_telemetry),
        Path(args.registry),
        Path(args.dataset_root),
        Path(args.metrics_3b_output) if args.metrics_3b_output else None,
        Path(args.metrics_7b_output),
        Path(args.comparison_output),
        args.prediction_field,
    )


def build_parser():
    parser = argparse.ArgumentParser(description="B1 M3DocRAG baseline")
    parser.add_argument("--dataset-root", default=str(DATASET_ROOT))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate").set_defaults(func=cmd_validate)
    select = sub.add_parser("select-smoke")
    select.add_argument("--count", type=int, required=True); select.add_argument("--seed", type=int, default=20260824); select.add_argument("--output", required=True); select.set_defaults(func=cmd_select)
    for name, func in (("render", cmd_render), ("embed", cmd_embed), ("retrieve", cmd_retrieve)):
        p = sub.add_parser(name); p.add_argument("--sample-ids"); p.add_argument("--doc-id")
        if name == "render":
            p.add_argument("--pages-root", default=str(PAGES_ROOT)); p.add_argument("--dpi", type=int, default=144); p.add_argument("--force", action="store_true")
        else:
            p.add_argument("--pages-root", default=str(PAGES_ROOT)); p.add_argument("--embeddings-root", default=str(EMBEDDINGS_ROOT)); p.add_argument("--colpali-backbone", default=COLPALI_BACKBONE); p.add_argument("--colpali-adapter", default=COLPALI_ADAPTER)
            if name == "embed": p.add_argument("--batch-size", type=int, default=1); p.add_argument("--force", action="store_true")
            else: p.add_argument("--top-k", type=int, default=5); p.add_argument("--output", required=True)
        p.set_defaults(func=func)
    generate = sub.add_parser("generate"); generate.add_argument("--input", required=True); generate.add_argument("--output", required=True); generate.add_argument("--reader-model", default=READER_MODEL); generate.add_argument("--top-k", type=int, default=3); generate.add_argument("--max-new-tokens", type=int, default=128); generate.add_argument("--max-pixels", type=int, default=1024 * 28 * 28); generate.add_argument("--limit", type=int, default=None); generate.set_defaults(func=cmd_generate)
    evaluate = sub.add_parser("evaluate"); evaluate.add_argument("--input", required=True); evaluate.add_argument("--output", required=True); evaluate.set_defaults(func=cmd_evaluate)
    extract_local = sub.add_parser("extract-local-answers")
    extract_local.add_argument("--input", required=True)
    extract_local.add_argument("--output", required=True)
    extract_local.add_argument("--model", default=READER_MODEL)
    extract_local.add_argument("--max-new-tokens", type=int, default=128)
    extract_local.set_defaults(func=cmd_extract_local)
    extract_openai = sub.add_parser("extract-openai-answers")
    extract_openai.add_argument("--input", required=True)
    extract_openai.add_argument("--output", required=True)
    extract_openai.add_argument("--model")
    extract_openai.add_argument("--prompt", default=str(OFFICIAL_EXTRACTION_PROMPT))
    extract_openai.add_argument("--max-attempts", type=int, default=5)
    extract_openai.add_argument("--limit", type=int)
    extract_openai.add_argument("--force", action="store_true")
    extract_openai.set_defaults(func=cmd_extract_openai)
    audited = sub.add_parser("evaluate-audited")
    audited.add_argument("--input", required=True)
    audited.add_argument("--registry", required=True)
    audited.add_argument("--output", required=True)
    audited.add_argument("--prediction-field", default="local_extracted_answer")
    audited.set_defaults(func=cmd_evaluate_audited)
    oracle = sub.add_parser("generate-oracle")
    oracle.add_argument("--registry", required=True)
    oracle.add_argument("--output", required=True)
    oracle.add_argument("--population-output", required=True)
    oracle.add_argument("--pages-root", default=str(PAGES_ROOT))
    oracle.add_argument("--reader-model", default=READER_MODEL)
    oracle.add_argument("--visual-tokens-per-page", type=int, default=512)
    oracle.add_argument("--max-new-tokens", type=int, default=32)
    oracle.add_argument("--sample-ids")
    oracle.add_argument("--require-all-cuda", action="store_true")
    oracle.set_defaults(func=cmd_generate_oracle)
    compare = sub.add_parser("compare-oracle")
    compare.add_argument("--b1-input", required=True)
    compare.add_argument("--oracle-input", required=True)
    compare.add_argument("--registry", required=True)
    compare.add_argument("--output", required=True)
    compare.add_argument("--prediction-field", default="local_extracted_answer")
    compare.set_defaults(func=cmd_compare_oracle)
    resolution = sub.add_parser("compare-oracle-resolutions")
    resolution.add_argument("--input-512", required=True)
    resolution.add_argument("--input-768", required=True)
    resolution.add_argument("--input-1024", required=True)
    resolution.add_argument("--sample-ids", required=True)
    resolution.add_argument("--output", required=True)
    resolution.set_defaults(func=cmd_compare_resolutions)
    readers = sub.add_parser("compare-readers")
    readers.add_argument("--reader-3b-input", required=True)
    readers.add_argument("--reader-7b-input", required=True)
    readers.add_argument("--reader-3b-telemetry", required=True)
    readers.add_argument("--registry", required=True)
    readers.add_argument("--metrics-3b-output")
    readers.add_argument("--metrics-7b-output", required=True)
    readers.add_argument("--comparison-output", required=True)
    readers.add_argument("--prediction-field", default="local_extracted_answer")
    readers.set_defaults(func=cmd_compare_readers)
    return parser


def main():
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
