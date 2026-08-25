from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import torch

from .bge_runtime import index_documents, retrieve_samples
from .comparison import controlled_compare, qualitative_examples
from .config import (
    B1_AUDITED_METRICS, B1_REGISTRY, B1_RETRIEVAL, CACHE_ROOT, CHUNK_OVERLAP,
    CHUNK_SIZE, DATASET_ROOT, MODEL_NAME, MODEL_REVISION, OUTPUTS_ROOT,
)
from .io_utils import read_jsonl, sha256_file, write_json, write_jsonl
from .metrics import metrics_with_categories
from .population import load_audited_population, population_manifest


def package_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def git_value(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8").strip()


def nvidia_driver() -> str | None:
    if not torch.cuda.is_available():
        return None
    return subprocess.check_output(
        ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
        text=True,
        encoding="utf-8",
    ).strip().splitlines()[0]


def common(args):
    registry = Path(args.registry)
    b1_retrieval = Path(args.b1_retrieval)
    return load_audited_population(registry, b1_retrieval)


def cmd_validate(args):
    samples = common(args)
    docs = Path(args.dataset_root) / "documents"
    missing = [sample.doc_id for sample in samples if not (docs / sample.doc_id).is_file()]
    payload = {**population_manifest(Path(args.registry), Path(args.b1_retrieval), samples), "missing_pdfs": missing}
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    if missing:
        raise SystemExit(1)


def cmd_index(args):
    samples = common(args)
    result = index_documents(
        samples, Path(args.dataset_root), Path(args.cache_root), args.model, args.revision,
        args.chunk_size, args.chunk_overlap, args.batch_size, args.force,
    )
    write_json(Path(args.telemetry_output), result)
    print(json.dumps(result, indent=2, ensure_ascii=False))


def cmd_retrieve(args):
    samples = common(args)
    rows, telemetry = retrieve_samples(
        samples, Path(args.cache_root), args.model, args.revision,
        args.chunk_size, args.chunk_overlap, args.query_batch_size,
    )
    write_jsonl(Path(args.output), rows)
    write_json(Path(args.telemetry_output), telemetry)
    print(json.dumps({"output": args.output, "samples": len(rows), "telemetry": telemetry}, indent=2, ensure_ascii=False))


def cmd_evaluate(args):
    rows = read_jsonl(Path(args.input))
    metrics = metrics_with_categories(rows)
    write_json(Path(args.output), metrics)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


def cmd_compare(args):
    comparison, complementarity = controlled_compare(
        Path(args.b0_input), Path(args.b1_retrieval), Path(args.registry),
        Path(args.b1_metrics), Path(args.output), Path(args.complementarity_output),
    )
    examples = qualitative_examples(Path(args.b0_input), Path(args.b1_retrieval), complementarity)
    write_json(Path(args.qualitative_output), {"selection": "first two frozen-order samples per available group", "examples": examples})
    print(json.dumps({"overall": comparison["overall"], "hit_at_3": complementarity["hit_at_3"]}, indent=2, ensure_ascii=False))


def cmd_manifest(args):
    samples = common(args)
    index_telemetry = json.loads(Path(args.index_telemetry).read_text(encoding="utf-8"))
    query_telemetry = json.loads(Path(args.query_telemetry).read_text(encoding="utf-8"))
    payload = {
        "milestone": "B0.1 BGE-M3 dense text retrieval baseline",
        "implementation_commit": git_value("rev-parse", "HEAD"),
        "branch": git_value("branch", "--show-current"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "libraries": {
            "torch": torch.__version__,
            "transformers": package_version("transformers"),
            "FlagEmbedding": package_version("FlagEmbedding"),
            "sentence-transformers": package_version("sentence-transformers"),
            "PyMuPDF": package_version("PyMuPDF"),
        },
        "cuda": {
            "available": torch.cuda.is_available(),
            "runtime": torch.version.cuda,
            "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "driver": nvidia_driver(),
        },
        "model": {
            "name": args.model,
            "revision": args.revision,
            "dense_only": True,
            "embedding_dimension": 1024,
            "normalized": True,
            "similarity": "dot_product_of_l2_normalized_dense_vectors",
            "query_instruction": None,
        },
        "chunking": {"chunk_size": args.chunk_size, "chunk_overlap": args.chunk_overlap, "cross_page": False},
        "page_aggregation": "max",
        "population": population_manifest(Path(args.registry), Path(args.b1_retrieval), samples),
        "artifacts": {
            "b0_retrieval_sha256": sha256_file(Path(args.b0_input)),
            "b0_metrics_sha256": sha256_file(Path(args.b0_metrics)),
            "b0_vs_b1_sha256": sha256_file(Path(args.comparison)),
            "complementarity_sha256": sha256_file(Path(args.complementarity)),
        },
        "resource": {"index": index_telemetry, "query_retrieval": query_telemetry},
    }
    write_json(Path(args.output), payload)
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def add_common(parser):
    parser.add_argument("--dataset-root", default=str(DATASET_ROOT))
    parser.add_argument("--registry", default=str(B1_REGISTRY))
    parser.add_argument("--b1-retrieval", default=str(B1_RETRIEVAL))


def add_model(parser):
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--revision", default=MODEL_REVISION)
    parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=CHUNK_OVERLAP)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B0.1 BGE-M3 dense text retrieval baseline")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate"); add_common(validate); validate.set_defaults(func=cmd_validate)
    index = sub.add_parser("index"); add_common(index); add_model(index)
    index.add_argument("--cache-root", default=str(CACHE_ROOT)); index.add_argument("--batch-size", type=int, default=2)
    index.add_argument("--telemetry-output", default=str(OUTPUTS_ROOT / "b0_embedding_telemetry.json")); index.add_argument("--force", action="store_true"); index.set_defaults(func=cmd_index)
    retrieve = sub.add_parser("retrieve"); add_common(retrieve); add_model(retrieve)
    retrieve.add_argument("--cache-root", default=str(CACHE_ROOT)); retrieve.add_argument("--query-batch-size", type=int, default=1)
    retrieve.add_argument("--output", default=str(OUTPUTS_ROOT / "b0_bge_retrieval.jsonl")); retrieve.add_argument("--telemetry-output", default=str(OUTPUTS_ROOT / "b0_query_telemetry.json")); retrieve.set_defaults(func=cmd_retrieve)
    evaluate = sub.add_parser("evaluate"); evaluate.add_argument("--input", default=str(OUTPUTS_ROOT / "b0_bge_retrieval.jsonl")); evaluate.add_argument("--output", default=str(OUTPUTS_ROOT / "b0_bge_metrics.json")); evaluate.set_defaults(func=cmd_evaluate)
    compare = sub.add_parser("compare"); add_common(compare)
    compare.add_argument("--b0-input", default=str(OUTPUTS_ROOT / "b0_bge_retrieval.jsonl")); compare.add_argument("--b1-metrics", default=str(B1_AUDITED_METRICS))
    compare.add_argument("--output", default=str(OUTPUTS_ROOT / "b0_vs_b1_retrieval.json")); compare.add_argument("--complementarity-output", default=str(OUTPUTS_ROOT / "b0_b1_complementarity.json")); compare.add_argument("--qualitative-output", default=str(OUTPUTS_ROOT / "b0_qualitative_examples.json")); compare.set_defaults(func=cmd_compare)
    manifest = sub.add_parser("manifest"); add_common(manifest); add_model(manifest)
    manifest.add_argument("--index-telemetry", default=str(OUTPUTS_ROOT / "b0_embedding_telemetry.json")); manifest.add_argument("--query-telemetry", default=str(OUTPUTS_ROOT / "b0_query_telemetry.json")); manifest.add_argument("--b0-input", default=str(OUTPUTS_ROOT / "b0_bge_retrieval.jsonl")); manifest.add_argument("--b0-metrics", default=str(OUTPUTS_ROOT / "b0_bge_metrics.json")); manifest.add_argument("--comparison", default=str(OUTPUTS_ROOT / "b0_vs_b1_retrieval.json")); manifest.add_argument("--complementarity", default=str(OUTPUTS_ROOT / "b0_b1_complementarity.json")); manifest.add_argument("--output", default=str(OUTPUTS_ROOT / "b0_experiment_manifest.json")); manifest.set_defaults(func=cmd_manifest)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
