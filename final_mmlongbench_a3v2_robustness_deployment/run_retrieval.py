from __future__ import annotations

import gc
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
MANIFEST = HERE / "FULL1091_POPULATION_MANIFEST.json"
CONFIG = HERE / "FROZEN_EXECUTION_CONFIG.json"
RAW = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
LOCK = HERE / "A3_V2_FULL1091_RETRIEVAL_LOCK.json"
TELEMETRY = HERE / "RETRIEVAL_TELEMETRY.json"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
PREPARED = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_prepared_evidence.jsonl"
BGE_CHUNKS = ROOT / "hybrid_v1_p1" / "cache" / "bge"
BGE_PAGES = ROOT / "hybrid_v1_p1" / "cache" / "bge_text"
HF = Path.home() / ".cache" / "huggingface" / "hub"
BGE_SNAPSHOT = HF / "models--BAAI--bge-m3" / "snapshots" / "5617a9f61b028005a4858fdac845db406aefb181"
RERANKER_SNAPSHOT = HF / "models--BAAI--bge-reranker-v2-m3" / "snapshots" / "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
QWEN_SNAPSHOT = HF / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
SEED = 20260904


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def append_jsonl(path: Path, value: Any) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def percentile(values: list[float], fraction: float) -> float:
    return sorted(values)[max(0, math.ceil(fraction * len(values)) - 1)]


def selected_records(prepared: dict[str, Any]) -> list[dict[str, Any]]:
    records = sorted(prepared["a1_a3"]["records"], key=lambda row: int(row["bge_rank"]))
    return records[:20]


def candidate_identity(prepared: dict[str, Any]) -> str:
    return canonical_sha([
        {
            "chunk_id": row["chunk_id"],
            "bge_rank": int(row["bge_rank"]),
            "bge_score": float(row["bge_score"]),
            "text_sha256": row["text_sha256"],
        }
        for row in selected_records(prepared)
    ])


def input_identity(pop: dict[str, Any], c3: dict[str, Any], prepared: dict[str, Any], config_sha: str) -> str:
    return canonical_sha({
        "sample_id": pop["sample_id"],
        "question_sha256": pop["question_sha256"],
        "c3_page_set_sha256": c3["page_set_sha256"],
        "dense_top20_sha256": candidate_identity(prepared),
        "execution_config_sha256": config_sha,
    })


def load_chunks(ids: set[str]) -> dict[str, dict[str, Any]]:
    result = {}
    for path in sorted(BGE_CHUNKS.glob("*/chunks.jsonl")):
        for row in read_jsonl(path):
            if row["chunk_id"] in ids:
                require(row["chunk_id"] not in result, "Duplicate BGE chunk ID")
                result[row["chunk_id"]] = row
    require(result.keys() == ids, "Could not locate every frozen BGE top-20 chunk")
    return result


def load_pages(docs: set[str]) -> dict[tuple[str, int], str]:
    result = {}
    seen = set()
    for metadata_path in sorted(BGE_PAGES.glob("*/metadata.json")):
        metadata = read_json(metadata_path)
        doc_id = str(metadata["doc_id"])
        if doc_id not in docs:
            continue
        seen.add(doc_id)
        for row in read_jsonl(metadata_path.parent / "pages.jsonl"):
            result[(doc_id, int(row["page_idx"]))] = str(row["text"])
    require(seen == docs, "Missing frozen native page cache")
    return result


def historical_a3(prepared: dict[str, Any]) -> dict[str, Any]:
    accepted = prepared["a1_a3"]["accepted"]
    return {
        "accepted": accepted,
        "accepted_pages": sorted({int(row["page_idx"]) for row in accepted}),
        "accepted_count": len(accepted),
        "retained_qwen_content_tokens": int(prepared["a1_a3"]["retained_qwen_content_tokens"]),
        "packed_content_sha256": canonical_sha([{"page": row["page_idx"], "text": row["text"]} for row in accepted]),
        "records": prepared["a1_a3"]["records"],
    }


def main() -> None:
    require(subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() == BRANCH, "Wrong branch")
    config = read_json(CONFIG)
    manifest = read_json(MANIFEST)
    require(config["status"] == "FROZEN_BEFORE_NEW_MODEL_OUTPUT", "Execution config is not frozen")
    require(config["population_manifest_sha256"] == sha_file(MANIFEST), "Population manifest drift")
    require(config["execution_adapters"]["run_retrieval.py_sha256"] == sha_file(Path(__file__)), "Retrieval adapter drift")
    for relative, expected in config["frozen_inputs"].items():
        require(sha_file(ROOT / relative) == expected, f"Frozen dependency drift: {relative}")
    require(not LOCK.exists(), "Retrieval lock already exists; rerun forbidden")

    population = manifest["rows"]
    c3_rows = read_jsonl(C3)
    prepared_rows = read_jsonl(PREPARED)
    require(len(population) == len(c3_rows) == len(prepared_rows) == 1091, "Frozen input count mismatch")
    config_sha = sha_file(CONFIG)
    existing = read_jsonl(RAW)
    require(len(existing) <= 1091, "Checkpoint is longer than population")
    for old, pop, c3, prepared in zip(existing, population, c3_rows, prepared_rows):
        require(old["sample_id"] == pop["sample_id"], "Checkpoint sample-order drift")
        require(old["input_identity"] == input_identity(pop, c3, prepared, config_sha), "Checkpoint input drift")

    selected = {row["chunk_id"] for prepared in prepared_rows for row in selected_records(prepared)}
    chunks = load_chunks(selected)
    pages = load_pages({row["doc_id"] for row in population})

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    sys.path.insert(0, str(ROOT / "a3_v2_structure_rerank_smoke"))
    import run_smoke as smoke
    sys.path.insert(0, str(ROOT / "a3_v2_independent_confirmation"))
    import run_retrieval as frozen
    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from core import normalized_text_sha

    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    torch.backends.cuda.matmul.allow_tf32 = False
    bge_tokenizer = AutoTokenizer.from_pretrained(str(BGE_SNAPSHOT), local_files_only=True, use_fast=True)
    qwen_tokenizer = AutoTokenizer.from_pretrained(str(QWEN_SNAPSHOT), local_files_only=True, use_fast=True)
    ce_tokenizer = AutoTokenizer.from_pretrained(str(RERANKER_SNAPSHOT), local_files_only=True, use_fast=True)
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    require(device.type == "cuda", "Frozen deployment requires CUDA reranking")
    load_started = time.perf_counter()
    model = AutoModelForSequenceClassification.from_pretrained(
        str(RERANKER_SNAPSHOT), local_files_only=True, dtype=torch.float16, trust_remote_code=False
    ).to(device).eval()
    model_load_ms = (time.perf_counter() - load_started) * 1000

    completed = len(existing)
    for pop, c3, prepared in zip(population[completed:], c3_rows[completed:], prepared_rows[completed:]):
        require(pop["sample_id"] == c3["sample_id"] == prepared["sample_id"], "Runtime input alignment failure")
        started = time.perf_counter()
        records = selected_records(prepared)
        candidate_chunks = []
        candidates = []
        for record in records:
            chunk = chunks[record["chunk_id"]]
            require(normalized_text_sha(str(chunk.get("text", ""))) == record["text_sha256"], "Candidate text drift")
            candidate_chunks.append(chunk)
            candidates.append({
                "chunk_id": record["chunk_id"],
                "original_dense_rank": int(record["bge_rank"]),
                "original_dense_score": float(record["bge_score"]),
            })
        constructed = []
        for candidate, chunk in zip(candidates, candidate_chunks):
            constructed.extend(smoke.build_spans_for_candidate(
                candidate, chunk, pages[(pop["doc_id"], int(chunk["page_idx"]))], bge_tokenizer
            ))
        spans = smoke.merge_exact_spans(constructed)
        ce_started = time.perf_counter()
        ranked = frozen.score_spans(c3["question"], spans, ce_tokenizer, model, device, torch)
        ce_ms = (time.perf_counter() - ce_started) * 1000
        packed = frozen.compact_packed(smoke.pack_spans(ranked, qwen_tokenizer))
        total_ms = (time.perf_counter() - started) * 1000
        row = {
            "status": "RAW_RETRIEVAL_NO_GOLD",
            "sample_id": pop["sample_id"],
            "source_index": pop["source_index"],
            "doc_id": pop["doc_id"],
            "question_sha256": pop["question_sha256"],
            "answerable": pop["answerable"],
            "subgroup_tags": pop["subgroup_tags"],
            "input_identity": input_identity(pop, c3, prepared, config_sha),
            "c3_page_indices_0_based": c3["ordered_pages"],
            "c3_display_pages_1_based": [int(page) + 1 for page in c3["ordered_pages"]],
            "c3_image_sha256": c3["page_image_sha256"],
            "candidate_count": len(candidates),
            "constructed_spans": len(constructed),
            "merged_spans": len(spans),
            "arms": {"A3_FROZEN": historical_a3(prepared), "A3_V2": packed},
            "latency_ms": {"cross_encoder": round(ce_ms, 4), "total_rerank_pack": round(total_ms, 4)},
            "cuda": {
                "allocated_mb": round(torch.cuda.memory_allocated() / 1024**2, 2),
                "reserved_mb": round(torch.cuda.memory_reserved() / 1024**2, 2),
            },
            "gold_loaded": False,
            "Qwen_calls": 0,
            "external_calls": 0,
            "completed_utc": now(),
        }
        append_jsonl(RAW, row)
        completed += 1
        if completed % 10 == 0 or completed == 1091:
            print(json.dumps({"retrieval_completed": completed, "total": 1091, "last_ms": round(total_ms, 2)}), flush=True)

    rows = read_jsonl(RAW)
    require(len(rows) == 1091 and len({row["sample_id"] for row in rows}) == 1091, "Completed retrieval identity failure")
    total_times = [float(row["latency_ms"]["total_rerank_pack"]) for row in rows]
    ce_times = [float(row["latency_ms"]["cross_encoder"]) for row in rows]
    token_counts = [int(row["arms"]["A3_V2"]["retained_qwen_content_tokens"]) for row in rows]
    span_counts = [int(row["arms"]["A3_V2"]["accepted_count"]) for row in rows]
    page_counts = [len(row["arms"]["A3_V2"]["accepted_pages"]) for row in rows]
    dedup_removed = sum(
        record.get("dedup_reason") == "EXACT_OR_STRONG_NEAR_DUPLICATE"
        for row in rows for record in row["arms"]["A3_V2"]["records"]
    )
    telemetry = {
        "schema_version": 1,
        "status": "FULL1091_RETRIEVAL_TELEMETRY_COMPLETE_NO_GOLD",
        "rows": 1091,
        "model_load_ms": model_load_ms,
        "device": str(device),
        "dtype": str(torch.float16),
        "latency_ms": {
            "total_mean": statistics.fmean(total_times),
            "total_p50": statistics.median(total_times),
            "total_p95": percentile(total_times, 0.95),
            "cross_encoder_mean": statistics.fmean(ce_times),
            "cross_encoder_p50": statistics.median(ce_times),
            "cross_encoder_p95": percentile(ce_times, 0.95),
        },
        "packing": {
            "tokens_mean": statistics.fmean(token_counts),
            "tokens_p50": statistics.median(token_counts),
            "tokens_p95": percentile([float(value) for value in token_counts], 0.95),
            "tokens_max": max(token_counts),
            "spans_mean": statistics.fmean(span_counts),
            "pages_mean": statistics.fmean(page_counts),
            "exact_or_near_duplicates_removed": dedup_removed,
        },
        "memory": {
            "peak_cuda_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2,
            "oom": 0,
            "cpu_offload": False,
        },
        "gold_loaded": False,
        "Qwen_calls": 0,
        "external_calls": 0,
    }
    write_json(TELEMETRY, telemetry)
    lock = {
        "schema_version": 1,
        "status": "A3_V2_FULL1091_RETRIEVAL_RAW_LOCKED_NO_GOLD",
        "created_utc": now(),
        "rows": 1091,
        "unique_samples": 1091,
        "documents": len({row["doc_id"] for row in rows}),
        "answerable": sum(bool(row["answerable"]) for row in rows),
        "unanswerable": sum(not bool(row["answerable"]) for row in rows),
        "raw_sha256": sha_file(RAW),
        "telemetry_sha256": sha_file(TELEMETRY),
        "population_manifest_sha256": sha_file(MANIFEST),
        "execution_config_sha256": config_sha,
        "retrieval_adapter_sha256": sha_file(Path(__file__)),
        "frozen_span_implementation_sha256": config["frozen_inputs"]["a3_v2_structure_rerank_smoke/run_smoke.py"],
        "frozen_scoring_implementation_sha256": config["frozen_inputs"]["a3_v2_independent_confirmation/run_retrieval.py"],
        "token_cap_pass": max(token_counts) <= 1024,
        "gold_loaded": False,
        "Qwen_calls": 0,
        "external_calls": 0,
        "protocol_violation": False,
    }
    write_json(LOCK, lock)
    print(json.dumps(lock, indent=2), flush=True)
    del model
    gc.collect()
    torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
