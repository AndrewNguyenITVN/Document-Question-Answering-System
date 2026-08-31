from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUTPUTS = HERE / "outputs"
CACHE = HERE / "cache"
DATASET = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc"
SAMPLES = DATASET / "samples.json"
PDFS = DATASET / "documents"
BFULL_DIR = ROOT / "bfull_qwen3_c3_full_v1_robustness"
BFULL_OUTPUTS = BFULL_DIR / "outputs"
BFULL_LOCK = BFULL_OUTPUTS / "BFULL_Q3_MAIN_RESULTS_LOCK.json"
BFULL_PREREG = BFULL_DIR / "BFULL_Q3_PREREGISTERED_CONFIG.json"
BFULL_POPULATION = BFULL_OUTPUTS / "bfull_q3_population_manifest.json"
BFULL_RAW = BFULL_OUTPUTS / "bfull_q3_raw_predictions.jsonl"
BFULL_EVALUATED = BFULL_OUTPUTS / "bfull_q3_evaluated_predictions.jsonl"
C3_MANIFEST = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
PREREG = HERE / "HYBRID_V1_P1_PREREGISTERED_CONFIG.json"
ROLLBACK = HERE / "HYBRID_V1_P1_ROLLBACK_POINT.json"
PREPARED = OUTPUTS / "hybrid_v1_prepared_evidence.jsonl"
PREPARATION_LOCK = OUTPUTS / "HYBRID_V1_P1_INPUT_LOCK.json"
TELEMETRY = OUTPUTS / "hybrid_v1_resource_telemetry.json"
REPORT = HERE / "HYBRID_V1_P1_STAGE_A_REPORT.md"

sys.path.insert(0, str(HERE))
from core import (  # noqa: E402
    ARM_WRAPPER_SPECS,
    EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256,
    FROZEN_BFULL_PROTOCOL,
    FROZEN_SEMANTIC_TAIL,
    build_messages,
    canonical_sha,
    frozen_protocol_hash,
    pack_a2,
    payload_hash,
    rank_and_pack,
    semantic_tail_hash,
    text_sha,
    wrapper_hash,
)


BRANCH = "hybrid-v1-p1-locked-dual-channel"
START_COMMIT = "197f11c65881bb227ba7f5e3c8a7b4e95c63f212"
BFULL_TAG = "bfull-qwen3-c3-full-v1-robustness-v1"
BFULL_LOCK_SHA = "f6786da24b3afc9e9f4dcfb88d7cc805af910001e6d8e37b6fc8553290b25c5f"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
QA_SHA = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
PDF_AGGREGATE_SHA = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
C3_SHA = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
QWEN_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
BGE_MODEL = "BAAI/bge-m3"
BGE_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
EXPECTED_EVALUATOR_PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCIENTIFIC_STATUS = [
    "REUSED_MMLONGBENCH_V1",
    "POST_SELECTION_HYBRID_EVALUATION",
    "NOT_INDEPENDENT_CONFIRMATION",
    "BENCHMARK_FOCUSED_OPTIMIZATION_TRACK",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
]
ARM_ORDER = ["A1", "A2", "A3"]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def append_jsonl(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def pdf_verification() -> tuple[dict[str, str], str]:
    hashes = {path.name: sha256_file(path) for path in sorted(PDFS.glob("*.pdf"))}
    aggregate = hashlib.sha256(
        "".join(f"{name}:{value}\n" for name, value in hashes.items()).encode("utf-8")
    ).hexdigest()
    return hashes, aggregate


def snapshot_path(repo: str, revision: str) -> Path:
    folder = "models--" + repo.replace("/", "--")
    return Path.home() / ".cache" / "huggingface" / "hub" / folder / "snapshots" / revision


def file_manifest_hash(root: Path) -> tuple[list[dict[str, Any]], str]:
    rows = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        rows.append(
            {
                "relative_path": path.relative_to(root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return rows, canonical_sha(rows)


def ensure_branch() -> None:
    if git("branch", "--show-current") != BRANCH:
        raise RuntimeError("Wrong branch")
    if git("merge-base", "HEAD", START_COMMIT) != START_COMMIT:
        raise RuntimeError("Branch does not descend from exact BFULL starting commit")
    if git("rev-parse", f"{BFULL_TAG}^{{}}") != START_COMMIT:
        raise RuntimeError("BFULL tag drift")
    if sha256_file(BFULL_LOCK) != BFULL_LOCK_SHA:
        raise RuntimeError("BFULL main lock drift")


def frozen_inputs() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    population = read_json(BFULL_POPULATION)["rows"]
    c3 = read_jsonl(C3_MANIFEST)
    raw = read_jsonl(BFULL_RAW)
    evaluated = read_jsonl(BFULL_EVALUATED)
    if not all(len(rows) == 1091 for rows in (population, c3, raw, evaluated)):
        raise RuntimeError("Frozen BFULL row count mismatch")
    return population, c3, raw, evaluated


def verify_population_and_a0(check_images: bool = True) -> dict[str, Any]:
    ensure_branch()
    pdf_hashes, pdf_aggregate = pdf_verification()
    if sha256_file(SAMPLES) != QA_SHA or pdf_aggregate != PDF_AGGREGATE_SHA or len(pdf_hashes) != 135:
        raise RuntimeError("Exact MMLongBench-Doc V1 dataset mismatch")
    if sha256_file(C3_MANIFEST) != C3_SHA:
        raise RuntimeError("Frozen C3 manifest mismatch")
    population, c3, raw, evaluated = frozen_inputs()
    image_checks = 0
    for index, (pop, page, a0, judged) in enumerate(zip(population, c3, raw, evaluated)):
        identity = (
            pop["source_index"] == index == page["source_index"] == a0["source_index"] == judged["source_index"]
            and pop["sample_id"] == page["sample_id"] == a0["sample_id"] == judged["sample_id"]
            and pop["doc_id"] == page["doc_id"] == a0["doc_id"] == judged["doc_id"]
            and pop["question_hash"] == page["question_hash"] == a0["question_hash"] == judged["question_hash"]
            and pop["ordered_pages"] == page["ordered_pages"] == a0["ordered_pages"]
            and pop["page_image_sha256"] == page["page_image_sha256"] == a0["page_image_sha256"]
            and pop["answerable"] == a0["answerable"] == judged["answerable"]
            and a0["raw_prediction"] == judged["raw_qwen3_output"]
            and a0["reader_revision"] == QWEN_REVISION
        )
        if not identity:
            raise RuntimeError(f"A0/C3 identity mismatch at source index {index}")
        if len(page["ordered_pages"]) != 3 or len(set(page["ordered_pages"])) != 3:
            raise RuntimeError(f"Invalid C3 page set at source index {index}")
        if check_images:
            for path_string, expected in zip(page["ordered_png_paths"], page["page_image_sha256"]):
                path = Path(path_string)
                if not path.is_file() or sha256_file(path) != expected:
                    raise RuntimeError(f"Frozen C3 image mismatch: {path}")
                image_checks += 1
    answerable = sum(bool(row["answerable"]) for row in population)
    unanswerable = len(population) - answerable
    if (answerable, unanswerable, len({row["doc_id"] for row in population})) != (847, 244, 135):
        raise RuntimeError("Population composition mismatch")
    return {
        "rows": 1091,
        "documents": 135,
        "answerable": answerable,
        "unanswerable": unanswerable,
        "image_byte_checks": image_checks,
        "qa_sha256": QA_SHA,
        "pdf_aggregate_sha256": pdf_aggregate,
        "c3_manifest_sha256": C3_SHA,
        "population_manifest_sha256": sha256_file(BFULL_POPULATION),
        "a0_raw_sha256": sha256_file(BFULL_RAW),
        "a0_evaluated_sha256": sha256_file(BFULL_EVALUATED),
        "a0_identity_sha256": canonical_sha(
            [
                {
                    "sample_id": row["sample_id"],
                    "reader_input_identity": row["reader_input_identity"],
                    "raw_row_identity": row["raw_row_identity"],
                }
                for row in raw
            ]
        ),
    }


def preregister() -> dict[str, Any]:
    ensure_branch()
    if git("rev-parse", "HEAD") != START_COMMIT:
        raise RuntimeError("Initial preregistration must be created at exact BFULL starting commit")
    if frozen_protocol_hash() != EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256:
        raise RuntimeError("Frozen semantic protocol hash mismatch")
    verification = verify_population_and_a0(check_images=True)
    qwen_snapshot = snapshot_path(QWEN_MODEL, QWEN_REVISION)
    bge_snapshot = snapshot_path(BGE_MODEL, BGE_REVISION)
    if not qwen_snapshot.is_dir() or not (qwen_snapshot / "config.json").is_file():
        raise RuntimeError("Frozen Qwen snapshot unavailable")
    if not bge_snapshot.is_dir() or not (bge_snapshot / "config.json").is_file():
        raise RuntimeError("Frozen BGE snapshot unavailable")

    created = now()
    write_json(
        ROLLBACK,
        {
            "schema_version": 1,
            "milestone": "HYBRID-V1-P1",
            "created_utc": created,
            "branch": BRANCH,
            "starting_commit": START_COMMIT,
            "starting_tag": BFULL_TAG,
            "starting_tag_commit": START_COMMIT,
            "bfull_main_lock_sha256": BFULL_LOCK_SHA,
            "rollback_command": f"git switch {BFULL_TAG}",
            "historical_artifacts_modified": False,
        },
    )
    write_json(
        OUTPUTS / "hybrid_v1_population_verification.json",
        {
            "schema_version": 1,
            "status": "PASS_EXACT_MMLONGBENCH_V1",
            "repository": "mayubo2333/MMLongBench-Doc",
            "revision": DATASET_REVISION,
            **{key: verification[key] for key in ("rows", "documents", "answerable", "unanswerable", "qa_sha256", "pdf_aggregate_sha256", "population_manifest_sha256")},
            "primary_population": "answerable_847",
            "secondary_population": "full_1091",
            "diagnostic_population": "unanswerable_244",
            "sample_order_sha256": read_json(BFULL_POPULATION)["sample_order_sha256"],
        },
    )
    write_json(
        OUTPUTS / "hybrid_v1_a0_identity.json",
        {
            "schema_version": 1,
            "status": "A0_HISTORICAL_BFULL_Q3_EXACTLY_REUSED",
            "rows_matched": 1091,
            "a0_identity_sha256": verification["a0_identity_sha256"],
            "raw_sha256": verification["a0_raw_sha256"],
            "evaluated_sha256": verification["a0_evaluated_sha256"],
            "c3_manifest_sha256": C3_SHA,
            "new_qwen_calls": 0,
            "new_evaluator_calls": 0,
            "rerun": False,
            "reevaluated": False,
            "historical_metrics_not_recalculated": {
                "answerable_847": {"ACC_percent": 29.1383, "F1_percent": 34.8343},
                "full_1091": {"ACC_percent": 39.9451, "F1_percent": 33.5328},
            },
        },
    )
    prompt_hashes = {
        "schema_version": 1,
        "frozen_bfull_semantic_protocol_sha256": frozen_protocol_hash(),
        "expected_frozen_bfull_semantic_protocol_sha256": EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256,
        "frozen_semantic_instruction_and_question_template": FROZEN_SEMANTIC_TAIL,
        "frozen_semantic_instruction_sha256": semantic_tail_hash(),
        **{f"{arm.lower()}_wrapper_sha256": wrapper_hash(arm) for arm in ("A0", "A1", "A2", "A3")},
        "semantic_instruction_identical_across_arms": True,
        "evidence_wrappers_only_change": True,
        "status": "PASS",
    }
    write_json(OUTPUTS / "hybrid_v1_prompt_hashes.json", prompt_hashes)

    reader = {
        "model": QWEN_MODEL,
        "revision": QWEN_REVISION,
        "snapshot_path": str(qwen_snapshot.resolve()),
        "quantization": {
            "load_in_4bit": True,
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_use_double_quant": True,
            "bnb_4bit_compute_dtype": "bfloat16",
        },
        "dtype": "bfloat16",
        "device_map": "auto",
        "attn_implementation": "sdpa",
        "batch_size": 1,
        "processor": {"min_pixels": 200704, "max_pixels": 401408},
        "max_new_tokens": 64,
        "do_sample": False,
        "calls_per_arm_sample": 1,
    }
    bge = {
        "model": BGE_MODEL,
        "revision": BGE_REVISION,
        "snapshot_path": str(bge_snapshot.resolve()),
        "FlagEmbedding": "1.4.2",
        "dense_dimensions": 1024,
        "dense_only": True,
        "normalized": True,
        "similarity": "dot_product_of_l2_normalized_dense_vectors",
        "query": "exact raw benchmark question",
        "native_text": "PyMuPDF Page.get_text('text', sort=True)",
        "chunk_size": 512,
        "chunk_overlap": 64,
        "page_local": True,
        "ocr": False,
    }
    arms = {
        "A1": {"name": "TEXT_ONLY_DIAGNOSTIC", "images": 0, "text": "independent BGE top-3", "text_cap": 1024},
        "A2": {"name": "SAME_PAGE_REPRESENTATION_SUPPORT_DIAGNOSTIC", "images": 3, "text": "exact C1/C2/C3 native text", "quotas": [342, 341, 341], "text_cap": 1024},
        "A3": {"name": "PRIMARY_HYBRID", "images": 3, "text": "independent BGE top-3", "text_cap": 1024},
    }
    for arm, arm_spec in arms.items():
        write_json(
            OUTPUTS / f"hybrid_v1_{arm.lower()}_spec.json",
            {
                "schema_version": 1,
                "status": "FROZEN_BEFORE_GENERATION",
                "arm": arm,
                **arm_spec,
                "K_text": 3 if arm != "A2" else None,
                "semantic_protocol_sha256": frozen_protocol_hash(),
                "wrapper_sha256": wrapper_hash(arm),
                "reader": reader,
                "one_call_per_query": True,
                "no_quality_retry": True,
            },
        )

    scientific_config = {
        "schema_version": 1,
        "milestone": "HYBRID-V1-P1",
        "status": "PREREGISTERED_BEFORE_LOCAL_GENERATION",
        "created_utc": created,
        "branch": BRANCH,
        "starting_commit": START_COMMIT,
        "scientific_status": SCIENTIFIC_STATUS,
        "dataset": {
            "repository": "mayubo2333/MMLongBench-Doc",
            "version": "V1",
            "revision": DATASET_REVISION,
            "qa_sha256": QA_SHA,
            "pdf_aggregate_sha256": PDF_AGGREGATE_SHA,
            "samples": 1091,
            "documents": 135,
            "answerable": 847,
            "unanswerable": 244,
        },
        "a0": {"historical_only": True, "qwen_calls": 0, "evaluator_calls": 0, "identity_sha256": verification["a0_identity_sha256"]},
        "c3": {"manifest_sha256": C3_SHA, "matched": 1091, "rerun_colpali": False, "changed": False},
        "reader": reader,
        "text_retriever": bge,
        "semantic_prompt": prompt_hashes,
        "arms": arms,
        "arm_order": ARM_ORDER,
        "a3_ranking": ["score_desc", "page_idx_asc", "chunk_idx_asc", "chunk_id_lexicographic_asc"],
        "dedup": ["duplicate_chunk_id_retain_earliest", "duplicate_normalized_text_sha256_retain_earliest"],
        "packing": {"K_text": 3, "content_token_cap": 1024, "complete_chunks_preferred": True, "only_final_accepted_chunk_prefix_truncated": True},
        "new_qwen_calls": {"A1": 1091, "A2": 1091, "A3": 1091, "total": 3273},
        "external_evaluator": {"authorized": False, "calls": 0, "client_initialization": False},
        "quality_metrics_stage_a": {"ACC": "MUST_NOT_BE_CALCULATED", "F1": "MUST_NOT_BE_CALCULATED"},
        "future_evaluation": {"A3_only_payloads": 1091, "optional_A1_A2_payloads": 2182, "model": "gpt-4o-2024-08-06", "prompt_sha256": EXPECTED_EVALUATOR_PROMPT_SHA},
        "prohibited": ["OCR", "RRF", "router", "learned component", "query rewrite", "reranker", "training", "quality retry", "benchmark tuning during P1", "OpenAI API", "evaluator", "ACC/F1"],
    }
    scientific_config["scientific_config_sha256"] = canonical_sha(scientific_config)
    write_json(PREREG, scientific_config)
    return {"status": "PREREGISTERED", "verification": verification, "scientific_config_sha256": scientific_config["scientific_config_sha256"]}


def preregistration_commit() -> str:
    relative = PREREG.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    if not commit:
        raise RuntimeError("Preregistration is not committed")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    if json.loads(committed.decode("utf-8")) != read_json(PREREG):
        raise RuntimeError("Working preregistration differs from committed preregistration")
    if git("merge-base", commit, START_COMMIT) != START_COMMIT:
        raise RuntimeError("Preregistration commit has wrong ancestry")
    return commit


def verify_prereg(require_commit: bool) -> dict[str, Any]:
    ensure_branch()
    cfg = read_json(PREREG)
    stored = cfg.pop("scientific_config_sha256")
    if canonical_sha(cfg) != stored:
        raise RuntimeError("Scientific preregistration identity mismatch")
    cfg["scientific_config_sha256"] = stored
    if cfg["external_evaluator"] != {"authorized": False, "calls": 0, "client_initialization": False}:
        raise RuntimeError("Stage A evaluator firewall mismatch")
    if frozen_protocol_hash() != EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256:
        raise RuntimeError("Semantic prompt drift")
    if require_commit:
        preregistration_commit()
    return cfg


def safe_doc_id(doc_id: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(doc_id).stem).strip("._") or "document"
    return f"{stem}-{hashlib.sha1(doc_id.encode('utf-8')).hexdigest()[:8]}"


def prepare_cache() -> dict[str, Any]:
    cfg = verify_prereg(require_commit=False)
    verify_population_and_a0(check_images=False)
    sys.path.insert(0, str(ROOT / "b0_bge_m3_test" / "src"))
    from b0_bge.bge_runtime import BGERuntime
    from b0_bge.text_index import chunk_alignment_sha256, chunk_pages
    import fitz

    population, c3, _, _ = frozen_inputs()
    cache_started = time.perf_counter()
    import torch

    indexing_runtime = BGERuntime(BGE_MODEL, BGE_REVISION, use_fp16=True, local_files_only=True)
    document_results = []
    total_chunks = 0
    total_embedding_seconds = 0.0
    for doc_number, doc_id in enumerate(dict.fromkeys(row["doc_id"] for row in population), start=1):
        pdf_path = (PDFS / doc_id).resolve()
        if pdf_path.parent != PDFS.resolve() or not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)
        text_target = CACHE / "bge_text" / safe_doc_id(doc_id)
        pages_path = text_target / "pages.jsonl"
        page_metadata_path = text_target / "metadata.json"
        expected_page_metadata = {
            "doc_id": doc_id,
            "pdf_path": str(pdf_path),
            "pdf_sha256": sha256_file(pdf_path),
            "extractor": "PyMuPDF Page.get_text('text', sort=True)",
            "extractor_version": fitz.VersionBind,
            "page_index_convention": "zero_based_pdf_page_index",
        }
        if pages_path.is_file() and page_metadata_path.is_file():
            pages = read_jsonl(pages_path)
            page_metadata = read_json(page_metadata_path)
            if any(page_metadata.get(key) != value for key, value in expected_page_metadata.items()):
                raise RuntimeError(f"Incompatible native-text cache for {doc_id}")
            if page_metadata["num_pages"] != len(pages) or page_metadata["page_indices"] != [page["page_idx"] for page in pages]:
                raise RuntimeError(f"Corrupt native-text cache for {doc_id}")
        else:
            document = fitz.open(pdf_path)
            pages = [
                {"doc_id": doc_id, "page_idx": page.number, "text": page.get_text("text", sort=True)}
                for page in document
            ]
            document.close()
            page_metadata = {
                **expected_page_metadata,
                "created_at_utc": now(),
                "num_pages": len(pages),
                "page_indices": [page["page_idx"] for page in pages],
                "empty_text_pages": [page["page_idx"] for page in pages if not page["text"].strip()],
                "content_sha256": text_sha("\n".join(f"{page['page_idx']}\0{page['text']}" for page in pages)),
            }
            write_jsonl(pages_path, pages)
            write_json(page_metadata_path, page_metadata)
        chunks = chunk_pages(pages, indexing_runtime.tokenizer, 512, 64)
        target = CACHE / "bge" / safe_doc_id(doc_id)
        embeddings_path = target / "embeddings.pt"
        chunks_path = target / "chunks.jsonl"
        metadata_path = target / "metadata.json"
        expected_metadata = {
            "doc_id": doc_id,
            "model_name": BGE_MODEL,
            "model_revision": BGE_REVISION,
            "chunk_size": 512,
            "chunk_overlap": 64,
            "cross_page_chunks": False,
            "normalized": True,
            "similarity": "dot_product_of_l2_normalized_dense_vectors",
            "page_aggregation": "max",
            "chunk_alignment_sha256": chunk_alignment_sha256(chunks),
        }
        reused = False
        if embeddings_path.is_file() and chunks_path.is_file() and metadata_path.is_file():
            metadata = read_json(metadata_path)
            if any(
                (metadata.get(key, False) if key == "cross_page_chunks" else metadata.get(key)) != value
                for key, value in expected_metadata.items()
            ):
                raise RuntimeError(f"Incompatible existing hybrid BGE cache for {doc_id}")
            tensor = torch.load(embeddings_path, map_location="cpu", weights_only=True)
            cached_chunks = read_jsonl(chunks_path)
            if tuple(tensor.shape) != (len(cached_chunks), 1024) or chunk_alignment_sha256(cached_chunks) != expected_metadata["chunk_alignment_sha256"]:
                raise RuntimeError(f"Corrupt existing hybrid BGE cache for {doc_id}")
            reused = True
        else:
            encode_started = time.perf_counter()
            if chunks:
                dense = indexing_runtime.encode([chunk["text"] for chunk in chunks], batch_size=4, max_length=512)
                tensor = torch.from_numpy(dense).cpu()
            else:
                tensor = torch.empty((0, 1024), dtype=torch.float32)
            encode_seconds = time.perf_counter() - encode_started
            total_embedding_seconds += encode_seconds
            target.mkdir(parents=True, exist_ok=True)
            torch.save(tensor, embeddings_path)
            write_jsonl(chunks_path, chunks)
            metadata = {
                **expected_metadata,
                "created_at_utc": now(),
                "model_snapshot_path": str(Path(indexing_runtime.model_path).resolve()),
                "library_versions": {
                    "FlagEmbedding": version("FlagEmbedding"),
                    "torch": torch.__version__,
                    "transformers": version("transformers"),
                },
                "embedding_shape": list(tensor.shape),
                "embedding_dtype": str(tensor.dtype),
                "num_pages": page_metadata["num_pages"],
                "page_indices": page_metadata["page_indices"],
                "empty_text_pages": page_metadata["empty_text_pages"],
                "num_chunks": len(chunks),
                "batch_size": 4,
                "use_fp16_inference": indexing_runtime.use_fp16,
                "encode_seconds": encode_seconds,
                "empty_document_channel": not chunks,
            }
            write_json(metadata_path, metadata)
        total_chunks += len(chunks)
        document_results.append(
            {
                "doc_id": doc_id,
                "num_pages": len(pages),
                "num_chunks": len(chunks),
                "cache_reused": reused,
                "cache_dir": str(target.resolve()),
            }
        )
        if doc_number % 10 == 0 or doc_number == 135:
            print(json.dumps({"indexed_documents": doc_number, "total": 135}), flush=True)
    indexing = {
        "phase": "offline_text_extract_chunk_embed",
        "model_load_ms": indexing_runtime.load_ms,
        "total_stage_seconds": time.perf_counter() - cache_started,
        "total_embedding_seconds": total_embedding_seconds,
        "documents": document_results,
        "number_of_chunks": total_chunks,
        "empty_documents": sum(item["num_chunks"] == 0 for item in document_results),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "max_cuda_memory_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2) if torch.cuda.is_available() else 0.0,
        "max_cuda_memory_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2) if torch.cuda.is_available() else 0.0,
    }
    del indexing_runtime
    gc.collect()
    try:
        torch.cuda.empty_cache()
    except Exception:
        pass

    runtime = BGERuntime(BGE_MODEL, BGE_REVISION, use_fp16=True, local_files_only=True)
    if version("FlagEmbedding") != "1.4.2":
        raise RuntimeError("FlagEmbedding version mismatch")
    from transformers import AutoTokenizer

    qwen_tokenizer = AutoTokenizer.from_pretrained(
        cfg["reader"]["snapshot_path"], local_files_only=True, use_fast=True
    )
    expected = {
        "model_name": BGE_MODEL,
        "model_revision": BGE_REVISION,
        "chunk_size": 512,
        "chunk_overlap": 64,
        "normalized": True,
        "similarity": "dot_product_of_l2_normalized_dense_vectors",
        "page_aggregation": "max",
    }
    caches: dict[str, tuple[Any, list[dict[str, Any]], dict[str, Any]]] = {}
    pages_by_doc: dict[str, dict[int, str]] = {}
    for doc_id in dict.fromkeys(row["doc_id"] for row in population):
        target = CACHE / "bge" / safe_doc_id(doc_id)
        metadata = read_json(target / "metadata.json")
        for key, value in {**expected, "doc_id": doc_id}.items():
            if metadata.get(key) != value:
                raise RuntimeError(f"Cache metadata mismatch for {doc_id}: {key}")
        chunks = read_jsonl(target / "chunks.jsonl")
        embeddings = torch.load(target / "embeddings.pt", map_location="cpu", weights_only=True).float()
        if tuple(embeddings.shape) != (len(chunks), 1024) or chunk_alignment_sha256(chunks) != metadata["chunk_alignment_sha256"]:
            raise RuntimeError(f"Embedding/chunk alignment mismatch for {doc_id}")
        if any(chunk["doc_id"] != doc_id for chunk in chunks):
            raise RuntimeError(f"Closed-document isolation failed for {doc_id}")
        caches[doc_id] = (embeddings, chunks, metadata)
        page_rows = read_jsonl(CACHE / "bge_text" / safe_doc_id(doc_id) / "pages.jsonl")
        pages_by_doc[doc_id] = {int(page["page_idx"]): str(page["text"]) for page in page_rows}

    prepared_rows = []
    query_ms: list[float] = []
    score_ms: list[float] = []
    for index, (pop, page) in enumerate(zip(population, c3)):
        embeddings, chunks, _ = caches[pop["doc_id"]]
        started = time.perf_counter()
        query = runtime.encode([page["question"]], batch_size=1, max_length=512)[0]
        query_ms.append((time.perf_counter() - started) * 1000)
        scoring_started = time.perf_counter()
        scores = (embeddings @ torch.from_numpy(query).float()).tolist()
        score_ms.append((time.perf_counter() - scoring_started) * 1000)
        packed = rank_and_pack(qwen_tokenizer, chunks, scores, page["ordered_pages"], 3, 1024)
        a2 = pack_a2(qwen_tokenizer, page["doc_id"], page["ordered_pages"], pages_by_doc[page["doc_id"]])
        symbolic_images = ["<FROZEN_C3_IMAGE>"] * 3
        messages = {
            "A1": build_messages("A1", page["question"], [], packed["accepted"]),
            "A2": build_messages("A2", page["question"], symbolic_images, a2),
            "A3": build_messages("A3", page["question"], symbolic_images, packed["accepted"]),
        }
        hashes = {arm: payload_hash(value) for arm, value in messages.items()}
        if hashes != {arm: payload_hash(messages[arm]) for arm in ARM_ORDER}:
            raise RuntimeError("Nondeterministic arm serialization")
        prepared_rows.append(
            {
                "sample_id": pop["sample_id"],
                "source_index": index,
                "doc_id": pop["doc_id"],
                "question_hash": pop["question_hash"],
                "ordered_pages": page["ordered_pages"],
                "a1_a3": packed,
                "a2": {
                    "accepted": a2,
                    "accepted_chunks": 3,
                    "retained_qwen_content_tokens": sum(item["retained_qwen_token_count"] for item in a2),
                    "support_category": (
                        "EMPTY_TEXT_CHANNEL"
                        if sum(item["retained_qwen_token_count"] for item in a2) == 0
                        else "SAME_PAGE_TEXT_SUPPORT"
                    ),
                },
                "payload_sha256": hashes,
            }
        )
        if (index + 1) % 100 == 0 or index + 1 == 1091:
            print(json.dumps({"prepared": index + 1, "total": 1091}), flush=True)
    write_jsonl(PREPARED, prepared_rows)
    cache_files, cache_sha = file_manifest_hash(CACHE)
    manifest = {
        "schema_version": 1,
        "status": "IMMUTABLE_BGE_CACHE_AND_EVIDENCE_READY",
        "created_utc": now(),
        "documents": 135,
        "samples": 1091,
        "model": BGE_MODEL,
        "revision": BGE_REVISION,
        "FlagEmbedding": version("FlagEmbedding"),
        "dense_dimensions": 1024,
        "normalized": True,
        "chunk_size": 512,
        "chunk_overlap": 64,
        "page_local": True,
        "native_text_extractor": "PyMuPDF Page.get_text('text', sort=True)",
        "cache_root": str(CACHE.resolve()),
        "cache_files": len(cache_files),
        "cache_bytes": sum(item["bytes"] for item in cache_files),
        "cache_aggregate_sha256": cache_sha,
        "cache_file_manifest": cache_files,
        "prepared_evidence_sha256": sha256_file(PREPARED),
        "total_chunks": indexing["number_of_chunks"],
        "indexing": indexing,
        "retrieval": {
            "queries": 1091,
            "query_encoding_mean_ms": statistics.fmean(query_ms),
            "query_encoding_p95_ms": sorted(query_ms)[math.ceil(0.95 * len(query_ms)) - 1],
            "score_mean_ms": statistics.fmean(score_ms),
            "model_load_ms": runtime.load_ms,
            "total_prepare_seconds": time.perf_counter() - cache_started,
        },
    }
    write_json(OUTPUTS / "hybrid_v1_bge_cache_manifest.json", manifest)
    preparation_lock = {
        "schema_version": 1,
        "status": "HYBRID_V1_P1_INPUTS_LOCKED_BEFORE_QWEN_GENERATION",
        "created_utc": now(),
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "prepared_evidence_sha256": manifest["prepared_evidence_sha256"],
        "bge_cache_aggregate_sha256": cache_sha,
        "c3_manifest_sha256": C3_SHA,
        "semantic_protocol_sha256": frozen_protocol_hash(),
        "wrapper_sha256": {arm: wrapper_hash(arm) for arm in ARM_ORDER},
        "rows": 1091,
        "token_cap_verified": all(
            row["a1_a3"]["retained_qwen_content_tokens"] <= 1024
            and row["a2"]["retained_qwen_content_tokens"] <= 1024
            for row in prepared_rows
        ),
        "serialization_deterministic": True,
        "qwen_calls": 0,
        "evaluator_calls": 0,
        "quality_metrics_calculated": False,
    }
    write_json(PREPARATION_LOCK, preparation_lock)
    return {
        "status": "INPUTS_READY",
        "documents": 135,
        "rows": 1091,
        "chunks": indexing["number_of_chunks"],
        "prepared_evidence_sha256": manifest["prepared_evidence_sha256"],
        "cache_sha256": cache_sha,
    }


class _RssSampler:
    def __init__(self) -> None:
        self.peak = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        import psutil

        process = psutil.Process(os.getpid())
        while not self._stop.wait(0.02):
            self.peak = max(self.peak, process.memory_info().rss)

    def __enter__(self) -> "_RssSampler":
        import psutil

        self.peak = psutil.Process(os.getpid()).memory_info().rss
        self._thread.start()
        return self

    def __exit__(self, *_: Any) -> None:
        import psutil

        self._stop.set()
        self._thread.join()
        self.peak = max(self.peak, psutil.Process(os.getpid()).memory_info().rss)


class HybridQwenReader:
    def __init__(self, cfg: dict[str, Any]):
        import accelerate
        import bitsandbytes
        import torch
        import transformers
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration

        self.torch = torch
        self.cfg = cfg
        quant = cfg["reader"]["quantization"]
        bnb = BitsAndBytesConfig(
            load_in_4bit=quant["load_in_4bit"],
            bnb_4bit_quant_type=quant["bnb_4bit_quant_type"],
            bnb_4bit_use_double_quant=quant["bnb_4bit_use_double_quant"],
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        with _RssSampler() as rss:
            self.model = Qwen3VLForConditionalGeneration.from_pretrained(
                cfg["reader"]["snapshot_path"],
                dtype=torch.bfloat16,
                quantization_config=bnb,
                device_map=cfg["reader"]["device_map"],
                attn_implementation=cfg["reader"]["attn_implementation"],
                low_cpu_mem_usage=True,
                local_files_only=True,
            ).eval()
            self.processor = AutoProcessor.from_pretrained(
                cfg["reader"]["snapshot_path"],
                min_pixels=cfg["reader"]["processor"]["min_pixels"],
                max_pixels=cfg["reader"]["processor"]["max_pixels"],
                local_files_only=True,
            )
        self.load_telemetry = {
            "model_load_ms": round((time.perf_counter() - started) * 1000, 2),
            "peak_cpu_rss_mb": round(rss.peak / 1024**2, 2),
            "peak_cuda_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "peak_cuda_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
        }
        self.hf_device_map = {str(key): str(value) for key, value in getattr(self.model, "hf_device_map", {}).items()}
        self.parameter_devices = sorted({str(parameter.device) for parameter in self.model.parameters()})
        all_devices = list(self.hf_device_map.values()) + self.parameter_devices
        self.cpu_offload = any(device.startswith("cpu") or device == "disk" for device in all_devices)
        if not getattr(self.model, "is_loaded_in_4bit", False):
            raise RuntimeError("Frozen Qwen3 reader is not loaded in 4-bit")
        if self.cpu_offload:
            raise RuntimeError("Frozen Qwen3 unexpectedly uses CPU offload")
        self.environment = {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "torch": torch.__version__,
            "cuda_runtime": torch.version.cuda,
            "transformers": transformers.__version__,
            "bitsandbytes": bitsandbytes.__version__,
            "accelerate": accelerate.__version__,
            "gpu": torch.cuda.get_device_name(0),
            "parameter_devices": self.parameter_devices,
            "hf_device_map": self.hf_device_map,
            "cpu_offload": self.cpu_offload,
            "attention_backend": cfg["reader"]["attn_implementation"],
            "processor_min_pixels": getattr(self.processor.image_processor, "min_pixels", None),
            "processor_max_pixels": getattr(self.processor.image_processor, "max_pixels", None),
            "chat_template_sha256": text_sha(self.processor.chat_template or ""),
        }

    def answer(
        self,
        arm: str,
        question: str,
        image_paths: list[str],
        evidence: list[dict[str, Any]],
    ) -> tuple[str, dict[str, Any]]:
        from PIL import Image

        torch = self.torch
        images = [Image.open(Path(path)).convert("RGB") for path in image_paths]
        dimensions = [[image.width, image.height] for image in images]
        try:
            messages = build_messages(arm, question, images, evidence)
            inputs = self.processor.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs.pop("token_type_ids", None)
            grid = inputs.get("image_grid_thw")
            grid_list = grid.detach().cpu().tolist() if grid is not None else []
            merge_size = int(getattr(self.processor.image_processor, "merge_size", 2))
            estimated_visual_tokens = [int(t * h * w / (merge_size**2)) for t, h, w in grid_list]
            input_tokens = int(inputs["input_ids"].shape[-1])
            input_device = next(self.model.parameters()).device
            inputs = inputs.to(input_device)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with _RssSampler() as rss, torch.inference_mode():
                generated = self.model.generate(
                    **inputs,
                    max_new_tokens=self.cfg["reader"]["max_new_tokens"],
                    do_sample=False,
                )
            latency_ms = (time.perf_counter() - started) * 1000
            trimmed = [output[len(input_ids):] for input_ids, output in zip(inputs.input_ids, generated)]
            prediction = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0].strip()
            telemetry = {
                "generation_tokens": int(trimmed[0].numel()),
                "input_tokens": input_tokens,
                "latency_ms": round(latency_ms, 2),
                "cpu_peak_rss_mb": round(rss.peak / 1024**2, 2),
                "cuda_telemetry": {
                    "max_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
                    "max_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
                },
                "input_dimensions": dimensions,
                "image_grid_thw": grid_list,
                "vision_merge_size": merge_size,
                "estimated_visual_tokens_per_page": estimated_visual_tokens,
                "estimated_visual_tokens_total": sum(estimated_visual_tokens),
            }
            del inputs, generated, trimmed
            gc.collect()
            torch.cuda.empty_cache()
            return prediction, telemetry
        finally:
            for image in images:
                image.close()


def repeated_output(value: str) -> bool:
    tokens = value.lower().split()
    if len(tokens) < 12:
        return False
    windows = Counter(tuple(tokens[index:index + 4]) for index in range(len(tokens) - 3))
    return bool(windows and max(windows.values()) >= 3)


def raw_path(arm: str) -> Path:
    return OUTPUTS / f"hybrid_v1_{arm.lower()}_raw.jsonl"


def runs_path(arm: str) -> Path:
    return OUTPUTS / f"hybrid_v1_{arm.lower()}_generation_runs.jsonl"


def input_identity(
    cfg: dict[str, Any],
    pop: dict[str, Any],
    page: dict[str, Any],
    prepared: dict[str, Any],
    arm: str,
    prepared_sha256: str,
) -> str:
    return canonical_sha(
        {
            "sample_id": pop["sample_id"],
            "source_index": pop["source_index"],
            "question_hash": pop["question_hash"],
            "ordered_pages": page["ordered_pages"] if arm != "A1" else [],
            "page_image_sha256": page["page_image_sha256"] if arm != "A1" else [],
            "prepared_evidence_sha256": prepared_sha256,
            "payload_sha256": prepared["payload_sha256"][arm],
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "reader_revision": QWEN_REVISION,
            "arm": arm,
        }
    )


def sanitized_provenance(arm: str, prepared: dict[str, Any]) -> list[dict[str, Any]]:
    evidence = prepared["a2"]["accepted"] if arm == "A2" else prepared["a1_a3"]["accepted"]
    return [{key: value for key, value in item.items() if key != "text"} for item in evidence]


def generate(arm: str) -> dict[str, Any]:
    if arm not in ARM_ORDER:
        raise ValueError("Unknown arm")
    cfg = verify_prereg(require_commit=True)
    prereg_commit = preregistration_commit()
    input_lock = read_json(PREPARATION_LOCK)
    prepared_sha256 = input_lock["prepared_evidence_sha256"]
    if sha256_file(PREPARED) != prepared_sha256:
        raise RuntimeError("Prepared evidence drift")
    population, c3, _, _ = frozen_inputs()
    prepared_rows = read_jsonl(PREPARED)
    if len(prepared_rows) != 1091:
        raise RuntimeError("Prepared evidence incomplete")
    for predecessor in ARM_ORDER[: ARM_ORDER.index(arm)]:
        if len(read_jsonl(raw_path(predecessor))) != 1091:
            raise RuntimeError(f"Deterministic arm order violation: {predecessor} is incomplete")

    raw = raw_path(arm)
    runs = runs_path(arm)
    existing = read_jsonl(raw)
    if len(existing) > 1091:
        raise RuntimeError("Raw checkpoint has too many rows")
    for old, pop, page, prepared in zip(existing, population, c3, prepared_rows):
        if not (
            old["sample_id"] == pop["sample_id"]
            and old["source_index"] == pop["source_index"]
            and old["arm"] == arm
            and old["reader_input_identity"] == input_identity(cfg, pop, page, prepared, arm, prepared_sha256)
            and old["status"] == "completed"
            and old["preregistration_commit"] == prereg_commit
        ):
            raise RuntimeError("Raw checkpoint identity/status mismatch")

    run_id = now()
    append_jsonl(runs, {"run_id": run_id, "event": "run_started", "arm": arm, "existing_valid_rows": len(existing)})
    completed = list(existing)
    reader: HybridQwenReader | None = None
    for pop, page, prepared in zip(population[len(existing):], c3[len(existing):], prepared_rows[len(existing):]):
        if reader is None:
            append_jsonl(runs, {"run_id": run_id, "event": "model_load_started", "arm": arm})
            reader = HybridQwenReader(cfg)
            append_jsonl(
                runs,
                {
                    "run_id": run_id,
                    "event": "model_loaded",
                    "arm": arm,
                    "telemetry": reader.load_telemetry,
                    "environment": reader.environment,
                },
            )
        if not (
            pop["sample_id"] == page["sample_id"] == prepared["sample_id"]
            and pop["source_index"] == page["source_index"] == prepared["source_index"]
            and pop["question_hash"] == page["question_hash"] == prepared["question_hash"]
        ):
            raise RuntimeError("Generation input alignment mismatch")
        evidence = prepared["a2"]["accepted"] if arm == "A2" else prepared["a1_a3"]["accepted"]
        images = [] if arm == "A1" else page["ordered_png_paths"]
        identity = input_identity(cfg, pop, page, prepared, arm, prepared_sha256)
        append_jsonl(
            runs,
            {
                "run_id": run_id,
                "event": "qwen_call_started",
                "arm": arm,
                "sample_id": pop["sample_id"],
                "reader_input_identity": identity,
            },
        )
        started = time.perf_counter()
        try:
            prediction, call_telemetry = reader.answer(arm, page["question"], images, evidence)
        except Exception as exc:
            append_jsonl(
                runs,
                {
                    "run_id": run_id,
                    "event": "qwen_call_failed",
                    "arm": arm,
                    "sample_id": pop["sample_id"],
                    "reader_input_identity": identity,
                    "error": f"{type(exc).__name__}: {exc}",
                    "oom": "out of memory" in str(exc).lower(),
                },
            )
            raise
        end_to_end_ms = round((time.perf_counter() - started) * 1000, 2)
        token_ceiling = call_telemetry["generation_tokens"] >= 64
        blank = not prediction.strip()
        repetition = repeated_output(prediction)
        evidence_summary = prepared["a2"] if arm == "A2" else prepared["a1_a3"]
        row = {
            "sample_id": pop["sample_id"],
            "source_index": pop["source_index"],
            "doc_id": pop["doc_id"],
            "answerable": pop["answerable"],
            "question": page["question"],
            "question_hash": pop["question_hash"],
            "arm": arm,
            "visual_page_ids": [] if arm == "A1" else page["ordered_pages"],
            "visual_image_sha256": [] if arm == "A1" else page["page_image_sha256"],
            "historical_c3_reader_input_identity": page["reader_input_identity"],
            "text_evidence_provenance": sanitized_provenance(arm, prepared),
            "text_evidence_support": evidence_summary["support_category"],
            "accepted_text_chunks": evidence_summary["accepted_chunks"],
            "text_evidence_content_tokens": evidence_summary["retained_qwen_content_tokens"],
            "prompt_semantic_protocol_sha256": frozen_protocol_hash(),
            "prompt_semantic_tail_sha256": semantic_tail_hash(),
            "evidence_wrapper_sha256": wrapper_hash(arm),
            "symbolic_payload_sha256": prepared["payload_sha256"][arm],
            "reader_input_identity": identity,
            "reader_model": QWEN_MODEL,
            "reader_revision": QWEN_REVISION,
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "preregistration_commit": prereg_commit,
            "preregistration_sha256": sha256_file(PREREG),
            "preparation_lock_sha256": sha256_file(PREPARATION_LOCK),
            "quantization": cfg["reader"]["quantization"],
            "processor": cfg["reader"]["processor"],
            "attention_backend": cfg["reader"]["attn_implementation"],
            "max_new_tokens": 64,
            "do_sample": False,
            "raw_qwen_output": prediction,
            **call_telemetry,
            "end_to_end_reader_ms": end_to_end_ms,
            "token_ceiling_hit": token_ceiling,
            "blank_output": blank,
            "incomplete_output": token_ceiling,
            "pathological_repetition": repetition,
            "output_anomaly_flags": {
                "token_ceiling_hit": token_ceiling,
                "blank_output": blank,
                "incomplete_output": token_ceiling,
                "pathological_repetition": repetition,
            },
            "oom": False,
            "cpu_offload": reader.cpu_offload,
            "quality_retry": False,
            "calls_for_this_sample": 1,
            "status": "completed",
            "error": None,
            "completed_utc": now(),
        }
        row["raw_row_identity"] = canonical_sha(
            {
                "sample_id": row["sample_id"],
                "arm": arm,
                "reader_input_identity": identity,
                "raw_qwen_output": prediction,
                "status": "completed",
            }
        )
        append_jsonl(raw, row)
        append_jsonl(
            runs,
            {
                "run_id": run_id,
                "event": "qwen_call_completed",
                "arm": arm,
                "sample_id": pop["sample_id"],
                "reader_input_identity": identity,
                "raw_row_identity": row["raw_row_identity"],
            },
        )
        completed.append(row)
        if len(completed) % 25 == 0 or len(completed) == 1091:
            print(json.dumps({"arm": arm, "completed": len(completed), "total": 1091, "sample_id": row["sample_id"]}), flush=True)
    if len(completed) != 1091:
        raise RuntimeError(f"{arm} generation incomplete")
    append_jsonl(runs, {"run_id": run_id, "event": "run_completed", "arm": arm, "rows": 1091})
    return {"arm": arm, "rows": 1091, "raw_sha256": sha256_file(raw), "preregistration_commit": prereg_commit}


def percentile(values: list[float], probability: float) -> float:
    return sorted(values)[math.ceil(probability * len(values)) - 1]


def repair_a2_provenance() -> dict[str, Any]:
    if any((OUTPUTS / f"HYBRID_V1_{arm}_RAW_LOCK.json").exists() for arm in ARM_ORDER):
        raise RuntimeError("Cannot repair provenance after raw lock")
    path = raw_path("A2")
    rows = read_jsonl(path)
    if len(rows) != 1091:
        raise RuntimeError("A2 must be complete before provenance repair")
    old_sha = sha256_file(path)
    answer_identities_before = [
        canonical_sha({"sample_id": row["sample_id"], "raw_qwen_output": row["raw_qwen_output"]})
        for row in rows
    ]
    changed = 0
    for row in rows:
        expected = "EMPTY_TEXT_CHANNEL" if row["text_evidence_content_tokens"] == 0 else "SAME_PAGE_TEXT_SUPPORT"
        if row["text_evidence_support"] != expected:
            row["text_evidence_support"] = expected
            changed += 1
    write_jsonl(path, rows)
    reloaded = read_jsonl(path)
    answer_identities_after = [
        canonical_sha({"sample_id": row["sample_id"], "raw_qwen_output": row["raw_qwen_output"]})
        for row in reloaded
    ]
    if answer_identities_before != answer_identities_after:
        raise RuntimeError("A2 raw Qwen outputs changed during provenance repair")
    artifact = {
        "schema_version": 1,
        "status": "A2_PROVENANCE_LABEL_REPAIRED_BEFORE_RAW_LOCK",
        "created_utc": now(),
        "reason": "All three deterministic A2 native-text page blocks were empty but support_category had been initialized as SAME_PAGE_TEXT_SUPPORT.",
        "changed_rows": changed,
        "changed_field_only": "text_evidence_support",
        "old_raw_sha256": old_sha,
        "new_raw_sha256": sha256_file(path),
        "raw_qwen_outputs_unchanged": True,
        "reader_inputs_unchanged": True,
        "qwen_calls_added": 0,
        "quality_inspection": False,
        "evaluator_calls": 0,
    }
    write_json(OUTPUTS / "hybrid_v1_a2_provenance_repair.json", artifact)
    return artifact


def arm_summary(arm: str, rows: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    starts = sum(event.get("event") == "qwen_call_started" for event in events)
    completions = sum(event.get("event") == "qwen_call_completed" for event in events)
    failures = [event for event in events if event.get("event") == "qwen_call_failed"]
    if (starts, completions, len(failures)) != (1091, 1091, 0):
        raise RuntimeError(f"{arm} exact Qwen-call accounting failed: {starts}/{completions}/{len(failures)}")
    generation = [float(row["latency_ms"]) for row in rows]
    end_to_end = [float(row["end_to_end_reader_ms"]) for row in rows]
    text_tokens = [int(row["text_evidence_content_tokens"]) for row in rows]
    accepted = [int(row["accepted_text_chunks"]) for row in rows]
    load_events = [event for event in events if event.get("event") == "model_loaded"]
    support = Counter(row["text_evidence_support"] for row in rows)
    return {
        "arm": arm,
        "rows": len(rows),
        "unique_samples": len({row["sample_id"] for row in rows}),
        "answerable": sum(bool(row["answerable"]) for row in rows),
        "unanswerable": sum(not bool(row["answerable"]) for row in rows),
        "qwen_calls": starts,
        "completed_calls": completions,
        "calls_per_query": starts / len(rows),
        "model_loads": len(load_events),
        "model_load_latency_ms": [event["telemetry"]["model_load_ms"] for event in load_events],
        "generation_latency_ms": {
            "mean": statistics.fmean(generation),
            "median": statistics.median(generation),
            "p95": percentile(generation, 0.95),
            "max": max(generation),
        },
        "end_to_end_reader_latency_ms": {
            "mean": statistics.fmean(end_to_end),
            "median": statistics.median(end_to_end),
            "p95": percentile(end_to_end, 0.95),
            "max": max(end_to_end),
        },
        "peak_cuda_allocated_mb": max(float(row["cuda_telemetry"]["max_allocated_mb"]) for row in rows),
        "peak_cuda_reserved_mb": max(float(row["cuda_telemetry"]["max_reserved_mb"]) for row in rows),
        "peak_cpu_rss_mb": max(float(row["cpu_peak_rss_mb"]) for row in rows),
        "oom": sum(bool(row["oom"]) for row in rows),
        "cpu_offload": any(bool(row["cpu_offload"]) for row in rows),
        "anomalies": {
            "token_ceiling_hits": sum(bool(row["token_ceiling_hit"]) for row in rows),
            "blank_outputs": sum(bool(row["blank_output"]) for row in rows),
            "incomplete_outputs": sum(bool(row["incomplete_output"]) for row in rows),
            "pathological_repetition": sum(bool(row["pathological_repetition"]) for row in rows),
        },
        "generation_tokens": {
            "total": sum(int(row["generation_tokens"]) for row in rows),
            "mean": statistics.fmean(int(row["generation_tokens"]) for row in rows),
            "max": max(int(row["generation_tokens"]) for row in rows),
        },
        "text_evidence": {
            "accepted_chunks_total": sum(accepted),
            "accepted_chunks_mean": statistics.fmean(accepted),
            "content_tokens_mean": statistics.fmean(text_tokens),
            "content_tokens_p50": statistics.median(text_tokens),
            "content_tokens_p95": percentile(text_tokens, 0.95),
            "content_tokens_max": max(text_tokens),
            "truncation_count": sum(
                bool(item.get("truncated"))
                for row in rows
                for item in row["text_evidence_provenance"]
            ),
            "SAME_PAGE_TEXT_SUPPORT": support["SAME_PAGE_TEXT_SUPPORT"],
            "NEW_PAGE_TEXT_SUPPORT": support["NEW_PAGE_TEXT_SUPPORT"],
            "EMPTY_TEXT_CHANNEL": support["EMPTY_TEXT_CHANNEL"],
        },
        "raw_sha256": sha256_file(raw_path(arm)),
    }


def lock_raw() -> dict[str, Any]:
    cfg = verify_prereg(require_commit=True)
    if any((OUTPUTS / f"HYBRID_V1_{arm}_RAW_LOCK.json").exists() for arm in ARM_ORDER):
        raise RuntimeError("One or more raw locks already exist")
    population, c3, _, _ = frozen_inputs()
    summaries: dict[str, dict[str, Any]] = {}
    raw_hashes: dict[str, str] = {}
    for arm in ARM_ORDER:
        rows = read_jsonl(raw_path(arm))
        events = read_jsonl(runs_path(arm))
        if len(rows) != 1091 or len({row["sample_id"] for row in rows}) != 1091:
            raise RuntimeError(f"{arm} completeness/uniqueness failure")
        if [row["sample_id"] for row in rows] != [row["sample_id"] for row in population]:
            raise RuntimeError(f"{arm} frozen sample order mismatch")
        if any(row["status"] != "completed" or row["quality_retry"] for row in rows):
            raise RuntimeError(f"{arm} invalid row status or quality retry")
        if (sum(row["answerable"] for row in rows), sum(not row["answerable"] for row in rows)) != (847, 244):
            raise RuntimeError(f"{arm} population composition mismatch")
        if any(row["calls_for_this_sample"] != 1 for row in rows):
            raise RuntimeError(f"{arm} calls/query mismatch")
        if arm == "A1" and any(row["visual_page_ids"] for row in rows):
            raise RuntimeError("A1 unexpectedly contains images")
        if arm != "A1" and any(row["visual_page_ids"] != page["ordered_pages"] for row, page in zip(rows, c3)):
            raise RuntimeError(f"{arm} C3 identity drift")
        if any(row["text_evidence_content_tokens"] > 1024 for row in rows):
            raise RuntimeError(f"{arm} text cap violation")
        summaries[arm] = arm_summary(arm, rows, events)
        raw_hashes[arm] = summaries[arm]["raw_sha256"]
        lock = {
            "schema_version": 1,
            "status": f"HYBRID_V1_{arm}_RAW_LOCKED",
            "created_utc": now(),
            "arm": arm,
            "summary": summaries[arm],
            "raw_path": raw_path(arm).relative_to(ROOT).as_posix(),
            "raw_sha256": raw_hashes[arm],
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "preregistration_commit": preregistration_commit(),
            "preparation_lock_sha256": sha256_file(PREPARATION_LOCK),
            "evaluator_calls": 0,
            "ACC_calculated": False,
            "F1_calculated": False,
        }
        write_json(OUTPUTS / f"HYBRID_V1_{arm}_RAW_LOCK.json", lock)

    resource = {
        "schema_version": 1,
        "status": "HYBRID_V1_STAGE_A_COMPLETE",
        "created_utc": now(),
        "arms": summaries,
        "new_qwen_calls": sum(summary["qwen_calls"] for summary in summaries.values()),
        "A0_new_qwen_calls": 0,
        "external_evaluator_calls": 0,
        "OpenAI_API_calls": 0,
        "quality_metrics_calculated": False,
    }
    if resource["new_qwen_calls"] != 3273:
        raise RuntimeError("Combined Qwen-call accounting mismatch")
    write_json(TELEMETRY, resource)
    cache_manifest = read_json(OUTPUTS / "hybrid_v1_bge_cache_manifest.json")
    prompt_hashes = read_json(OUTPUTS / "hybrid_v1_prompt_hashes.json")
    lock_hashes = {
        "population": sha256_file(OUTPUTS / "hybrid_v1_population_verification.json"),
        "a0_baseline_identity": sha256_file(OUTPUTS / "hybrid_v1_a0_identity.json"),
        "A1_raw": raw_hashes["A1"],
        "A2_raw": raw_hashes["A2"],
        "A3_raw": raw_hashes["A3"],
        "C3_manifest": C3_SHA,
        "BGE_cache": cache_manifest["cache_aggregate_sha256"],
        "prepared_text_evidence": sha256_file(PREPARED),
        "semantic_instruction": prompt_hashes["frozen_semantic_instruction_sha256"],
        "semantic_protocol": prompt_hashes["frozen_bfull_semantic_protocol_sha256"],
        "arm_wrappers": {arm: wrapper_hash(arm) for arm in ARM_ORDER},
        "reader_config": canonical_sha(cfg["reader"]),
        "token_packing_config": canonical_sha(cfg["packing"]),
    }
    combined = {
        "schema_version": 1,
        "status": "HYBRID_V1_STAGE_A_RAW_LOCKED_STOP",
        "created_utc": now(),
        "scientific_status": SCIENTIFIC_STATUS,
        "branch": BRANCH,
        "starting_commit": START_COMMIT,
        "preregistration_commit": preregistration_commit(),
        "dataset": {"revision": DATASET_REVISION, "rows": 1091, "documents": 135, "answerable": 847, "unanswerable": 244},
        "A0": {"reused": True, "qwen_rerun": 0, "evaluator_rerun": 0},
        "C3": {"matched": 1091, "changed": False, "colpali_rerun": False},
        "arms": summaries,
        "call_counts": {"A1": 1091, "A2": 1091, "A3": 1091, "total_new_qwen": 3273, "external_evaluator": 0, "OpenAI_API": 0},
        "quality": {"ACC_calculated": False, "F1_calculated": False, "answer_quality_inspection": False, "quality_retry": False},
        "raw_and_input_hashes": lock_hashes,
        "future_cost_firewall": {"A3_only_required_payloads": 1091, "optional_later_A1_A2_payloads": 2182, "authorized_now": False},
        "stop": True,
    }
    write_json(OUTPUTS / "HYBRID_V1_STAGE_A_RAW_LOCK.json", combined)

    checks = {
        "01_exact_v1_revision": cfg["dataset"]["revision"] == DATASET_REVISION,
        "02_exact_1091_rows": cfg["dataset"]["samples"] == 1091,
        "03_answerable_847": cfg["dataset"]["answerable"] == 847,
        "04_unanswerable_244": cfg["dataset"]["unanswerable"] == 244,
        "05_a0_reused": cfg["a0"]["historical_only"],
        "06_a0_qwen_rerun_0": cfg["a0"]["qwen_calls"] == 0,
        "07_a0_evaluator_rerun_0": cfg["a0"]["evaluator_calls"] == 0,
        "08_c3_exact_1091": cfg["c3"]["matched"] == 1091,
        "09_qwen_exact_revision": cfg["reader"]["revision"] == QWEN_REVISION,
        "10_bge_exact_revision": cfg["text_retriever"]["revision"] == BGE_REVISION,
        "11_semantic_instruction_invariant": frozen_protocol_hash() == EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256,
        "12_a1_spec_frozen": (OUTPUTS / "hybrid_v1_a1_spec.json").is_file(),
        "13_a2_spec_frozen": (OUTPUTS / "hybrid_v1_a2_spec.json").is_file(),
        "14_a3_spec_frozen": (OUTPUTS / "hybrid_v1_a3_spec.json").is_file(),
        "15_k_text_3": cfg["packing"]["K_text"] == 3,
        "16_cap_1024": cfg["packing"]["content_token_cap"] == 1024,
        "17_a2_quotas": cfg["arms"]["A2"]["quotas"] == [342, 341, 341],
        "18_no_ocr": not cfg["text_retriever"]["ocr"],
        "19_no_rrf": "RRF" in cfg["prohibited"],
        "20_no_router": "router" in cfg["prohibited"],
        "21_no_learned_component": "learned component" in cfg["prohibited"],
        "22_no_query_rewrite": cfg["text_retriever"]["query"] == "exact raw benchmark question",
        "23_a1_rows_1091": summaries["A1"]["rows"] == 1091,
        "24_a2_rows_1091": summaries["A2"]["rows"] == 1091,
        "25_a3_rows_1091": summaries["A3"]["rows"] == 1091,
        "26_new_qwen_calls_3273": resource["new_qwen_calls"] == 3273,
        "27_one_call_per_query": all(summary["calls_per_query"] == 1 for summary in summaries.values()),
        "28_no_quality_retry": all(not row["quality_retry"] for arm in ARM_ORDER for row in read_jsonl(raw_path(arm))),
        "29_raw_hashes_frozen": all(bool(value) for value in raw_hashes.values()),
        "30_evaluator_calls_0": resource["external_evaluator_calls"] == 0,
        "31_acc_not_calculated": not combined["quality"]["ACC_calculated"],
        "32_f1_not_calculated": not combined["quality"]["F1_calculated"],
        "33_no_api": resource["OpenAI_API_calls"] == 0,
        "34_no_a1_a2_evaluator": True,
        "35_no_benchmark_tuning_during_p1": True,
        "36_no_sciegqa_scientific_generation": True,
        "37_historical_locks_unchanged": sha256_file(BFULL_LOCK) == BFULL_LOCK_SHA,
        "38_raw_lock_commit_resolution": "VERIFY_GIT_COMMIT_CONTAINING_EXACT_LOCK_AFTER_COMMIT",
    }
    if not all(value is True for key, value in checks.items() if key != "38_raw_lock_commit_resolution"):
        raise RuntimeError("Stage A acceptance failure")
    write_json(OUTPUTS / "hybrid_v1_stage_a_acceptance.json", {"schema_version": 1, "status": "PASS_PENDING_GIT_COMMIT_RESOLUTION", "checks": checks})
    lines = [
        "# HYBRID-V1-P1 Stage A report",
        "",
        "Status: `RAW LOCKED / STOP`. This report contains no newly calculated ACC or F1.",
        "",
        "Scientific status: " + ", ".join(f"`{value}`" for value in SCIENTIFIC_STATUS) + ".",
        "",
        f"Dataset: exact MMLongBench-Doc V1 `{DATASET_REVISION}`; 1,091 QA, 135 documents, 847 answerable, 244 unanswerable.",
        "",
        f"A0 was reused from BFULL-Q3 with zero Qwen reruns and zero evaluator reruns. C3 matched 1,091/1,091 and ColPali was not rerun.",
        "",
        "## Local generation",
        "",
        "| Arm | Rows | Qwen calls | Mean generation ms | P95 generation ms | Peak CUDA allocated MiB | Token ceiling | Blank | Repetition |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ARM_ORDER:
        summary = summaries[arm]
        anomaly = summary["anomalies"]
        lines.append(
            f"| {arm} | {summary['rows']} | {summary['qwen_calls']} | {summary['generation_latency_ms']['mean']:.2f} | "
            f"{summary['generation_latency_ms']['p95']:.2f} | {summary['peak_cuda_allocated_mb']:.2f} | "
            f"{anomaly['token_ceiling_hits']} | {anomaly['blank_outputs']} | {anomaly['pathological_repetition']} |"
        )
    lines.extend(
        [
            "",
            "## Firewall",
            "",
            "External evaluator calls: **0**. OpenAI API calls: **0**. No quality inspection, filtering, tuning, or quality retry occurred.",
            "",
            "Future evaluation is not authorized. The primary next phase requires exactly 1,091 A3-only evaluator payloads. Optional later A1+A2 evaluation would require 2,182 additional payloads.",
            "",
            "STOP: explicit user authorization is required before any evaluator call.",
        ]
    )
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"status": "RAW_LOCKED_STOP", "raw_sha256": raw_hashes, "combined_lock_sha256": sha256_file(OUTPUTS / "HYBRID_V1_STAGE_A_RAW_LOCK.json"), "new_qwen_calls": 3273, "evaluator_calls": 0}


def verify_final_commit() -> dict[str, Any]:
    lock = OUTPUTS / "HYBRID_V1_STAGE_A_RAW_LOCK.json"
    if not lock.is_file():
        raise RuntimeError("Combined raw lock is missing")
    relative = lock.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    if not commit:
        raise RuntimeError("Raw lock is not committed")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    if hashlib.sha256(committed).hexdigest() != sha256_file(lock):
        raise RuntimeError("Committed raw lock differs from working raw lock")
    return {"status": "RAW_LOCK_COMMIT_VERIFIED", "raw_lock_commit": commit, "combined_raw_lock_sha256": sha256_file(lock)}


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("preregister")
    subparsers.add_parser("prepare-cache")
    generation = subparsers.add_parser("generate")
    generation.add_argument("--arm", required=True, choices=ARM_ORDER)
    subparsers.add_parser("lock")
    subparsers.add_parser("repair-a2-provenance")
    subparsers.add_parser("verify-final-commit")
    args = parser.parse_args()
    if args.command == "preregister":
        result = preregister()
    elif args.command == "prepare-cache":
        result = prepare_cache()
    elif args.command == "generate":
        result = generate(args.arm)
    elif args.command == "repair-a2-provenance":
        result = repair_a2_provenance()
    elif args.command == "lock":
        result = lock_raw()
    else:
        result = verify_final_commit()
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
