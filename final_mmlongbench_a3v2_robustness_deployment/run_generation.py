from __future__ import annotations

import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
MANIFEST = HERE / "FULL1091_POPULATION_MANIFEST.json"
EXECUTION_CONFIG = HERE / "FROZEN_EXECUTION_CONFIG.json"
QA_CONFIG = HERE / "QA_GENERATION_CONFIG.json"
RETRIEVAL_RAW = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
RETRIEVAL_LOCK = HERE / "A3_V2_FULL1091_RETRIEVAL_LOCK.json"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
RAW = HERE / "A3_V2_FULL1091_QA_RAW.jsonl"
LOCK = HERE / "A3_V2_FULL1091_RAW_LOCK.json"
RUNS = HERE / "QA_GENERATION_RUNS.jsonl"
TELEMETRY = HERE / "QA_GENERATION_TELEMETRY.json"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = Path.home() / ".cache" / "huggingface" / "hub" / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / QWEN_REVISION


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


def input_identity(pop: dict[str, Any], c3: dict[str, Any], retrieval: dict[str, Any], qa_config_sha: str) -> str:
    return canonical_sha({
        "sample_id": pop["sample_id"],
        "question_sha256": pop["question_sha256"],
        "c3_image_sha256": c3["page_image_sha256"],
        "packed_content_sha256": retrieval["arms"]["A3_V2"]["packed_content_sha256"],
        "qa_generation_config_sha256": qa_config_sha,
        "reader_revision": QWEN_REVISION,
        "max_new_tokens": 64,
    })


def main() -> None:
    require(subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() == BRANCH, "Wrong branch")
    require(not LOCK.exists(), "QA raw lock already exists; generation rerun forbidden")
    qa_config = read_json(QA_CONFIG)
    require(qa_config["status"] == "FROZEN_BEFORE_FULL1091_QWEN", "QA config is not frozen")
    require(qa_config["runner_sha256"] == sha_file(Path(__file__)), "QA generation runner drift")
    relative = QA_CONFIG.relative_to(ROOT).as_posix()
    config_commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True).strip()
    committed = subprocess.check_output(["git", "show", f"{config_commit}:{relative}"], cwd=ROOT)
    require(committed == QA_CONFIG.read_bytes(), "QA config is not committed byte-for-byte")

    retrieval_lock = read_json(RETRIEVAL_LOCK)
    require(sha_file(RETRIEVAL_RAW) == retrieval_lock["raw_sha256"], "Retrieval raw drift")
    require(retrieval_lock["gold_loaded"] is False and retrieval_lock["Qwen_calls"] == 0, "Retrieval firewall failure")
    retrieval_relative = RETRIEVAL_LOCK.relative_to(ROOT).as_posix()
    retrieval_commit = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", retrieval_relative], cwd=ROOT, text=True
    ).strip()
    retrieval_committed = subprocess.check_output(
        ["git", "show", f"{retrieval_commit}:{retrieval_relative}"], cwd=ROOT
    )
    require(retrieval_committed == RETRIEVAL_LOCK.read_bytes(), "Retrieval raw lock is not committed byte-for-byte")
    require(sha_file(EXECUTION_CONFIG) == qa_config["execution_config_sha256"], "Execution config drift")
    require(sha_file(MANIFEST) == qa_config["population_manifest_sha256"], "Population drift")
    require(QWEN_SNAPSHOT.is_dir(), "Pinned Qwen snapshot unavailable")

    manifest = read_json(MANIFEST)["rows"]
    c3_rows = read_jsonl(C3)
    retrieval_rows = read_jsonl(RETRIEVAL_RAW)
    require(len(manifest) == len(c3_rows) == len(retrieval_rows) == 1091, "QA input count mismatch")
    qa_config_sha = sha_file(QA_CONFIG)
    existing = read_jsonl(RAW)
    require(len(existing) <= 1091, "QA checkpoint is too long")
    for old, pop, c3, retrieval in zip(existing, manifest, c3_rows, retrieval_rows):
        require(old["sample_id"] == pop["sample_id"], "QA checkpoint order drift")
        require(old["input_identity"] == input_identity(pop, c3, retrieval, qa_config_sha), "QA checkpoint input drift")

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from run_hybrid_v1_p1 import HybridQwenReader
    sys.path.insert(0, str(ROOT / "a3_v2_independent_confirmation"))
    import run_qa as frozen_qa

    reader_config = {
        "reader": {
            "snapshot_path": str(QWEN_SNAPSHOT),
            "device_map": "auto",
            "attn_implementation": "sdpa",
            "processor": {"min_pixels": 200704, "max_pixels": 401408},
            "max_new_tokens": 64,
            "quantization": {
                "load_in_4bit": True,
                "bnb_4bit_quant_type": "nf4",
                "bnb_4bit_use_double_quant": True,
                "bnb_4bit_compute_dtype": "bfloat16",
            },
        }
    }
    append_jsonl(RUNS, {
        "event": "run_started",
        "utc": now(),
        "existing_valid_rows": len(existing),
        "infrastructure_resume": bool(existing),
        "qa_config_sha256": qa_config_sha,
    })
    reader = HybridQwenReader(reader_config)
    torch = reader.torch
    require(not reader.cpu_offload, "Frozen Qwen unexpectedly uses CPU offload")
    append_jsonl(RUNS, {
        "event": "model_loaded",
        "utc": now(),
        "load": reader.load_telemetry,
        "environment": reader.environment,
        "cpu_offload": reader.cpu_offload,
    })

    completed = len(existing)
    for pop, c3, retrieval in zip(manifest[completed:], c3_rows[completed:], retrieval_rows[completed:]):
        require(pop["sample_id"] == c3["sample_id"] == retrieval["sample_id"], "QA runtime alignment failure")
        identity = input_identity(pop, c3, retrieval, qa_config_sha)
        evidence = retrieval["arms"]["A3_V2"]["accepted"]
        before_allocated = torch.cuda.memory_allocated() / 1024**2
        before_reserved = torch.cuda.memory_reserved() / 1024**2
        started = time.perf_counter()
        try:
            prediction, call = frozen_qa.answer(
                reader, "A3_V2", c3["question"], c3["ordered_png_paths"], evidence
            )
        except Exception as exc:
            append_jsonl(RUNS, {
                "event": "call_failed",
                "utc": now(),
                "sample_id": pop["sample_id"],
                "input_identity": identity,
                "error": f"{type(exc).__name__}: {exc}",
                "quality_retry": False,
            })
            raise
        generation_e2e_ms = (time.perf_counter() - started) * 1000
        after_allocated = torch.cuda.memory_allocated() / 1024**2
        after_reserved = torch.cuda.memory_reserved() / 1024**2
        retrieval_ms = float(retrieval["latency_ms"]["total_rerank_pack"])
        row = {
            "status": "completed",
            "sample_id": pop["sample_id"],
            "source_index": pop["source_index"],
            "doc_id": pop["doc_id"],
            "question_sha256": pop["question_sha256"],
            "answerable": pop["answerable"],
            "subgroup_tags": pop["subgroup_tags"],
            "input_identity": identity,
            "c3_page_indices_0_based": c3["ordered_pages"],
            "c3_image_sha256": c3["page_image_sha256"],
            "packed_text_tokens": retrieval["arms"]["A3_V2"]["retained_qwen_content_tokens"],
            "packed_spans": retrieval["arms"]["A3_V2"]["accepted_count"],
            "packed_text_pages": len(retrieval["arms"]["A3_V2"]["accepted_pages"]),
            "packed_content_sha256": retrieval["arms"]["A3_V2"]["packed_content_sha256"],
            "text_provenance": [
                {key: value for key, value in item.items() if key not in {"text", "raw_source_text"}}
                for item in evidence
            ],
            "raw_qwen_output": prediction,
            "input_tokens": call["input_tokens"],
            "generated_tokens": call["generation_tokens"],
            "token_ceiling_hit": call["generation_tokens"] == 64,
            "finish_reason_available": False,
            "finish_reason": None,
            "latency_ms": {
                "rerank_pack": retrieval_ms,
                "qwen_generate": call["latency_ms"],
                "qwen_call_e2e": round(generation_e2e_ms, 2),
                "total_pipeline": round(retrieval_ms + generation_e2e_ms, 2),
            },
            "cuda": {
                "allocated_before_qwen_mb": round(before_allocated, 2),
                "reserved_before_qwen_mb": round(before_reserved, 2),
                "peak_qwen_allocated_mb": call["peak_cuda_allocated_mb"],
                "peak_qwen_reserved_mb": call["peak_cuda_reserved_mb"],
                "allocated_after_qwen_mb": round(after_allocated, 2),
                "reserved_after_qwen_mb": round(after_reserved, 2),
            },
            "blank": not prediction.strip(),
            "pathological_repetition": frozen_qa.repeated(prediction),
            "oom": False,
            "cpu_offload": False,
            "calls_for_sample": 1,
            "retry_count": 0,
            "infrastructure_retry": False,
            "quality_retry": False,
            "gold_loaded": False,
            "external_calls": 0,
            "completed_utc": now(),
        }
        append_jsonl(RAW, row)
        completed += 1
        if completed % 10 == 0 or completed == 1091:
            print(json.dumps({
                "generation_completed": completed,
                "total": 1091,
                "last_generation_ms": call["latency_ms"],
                "last_generated_tokens": call["generation_tokens"],
            }), flush=True)

    rows = read_jsonl(RAW)
    require(len(rows) == 1091 and len({row["sample_id"] for row in rows}) == 1091, "Completed QA identity failure")
    require(all(row["calls_for_sample"] == 1 and not row["quality_retry"] for row in rows), "QA call accounting failure")
    generation = [float(row["latency_ms"]["qwen_generate"]) for row in rows]
    total = [float(row["latency_ms"]["total_pipeline"]) for row in rows]
    ceilings = [row for row in rows if row["token_ceiling_hit"]]
    by_answerability = Counter("answerable" if row["answerable"] else "unanswerable" for row in ceilings)
    by_subgroup = Counter(tag for row in ceilings for tag in row["subgroup_tags"])
    telemetry = {
        "schema_version": 1,
        "status": "A3_V2_FULL1091_QA_TELEMETRY_COMPLETE_NO_GOLD",
        "rows": 1091,
        "model_load": reader.load_telemetry,
        "environment": reader.environment,
        "latency_ms": {
            "generation_mean": statistics.fmean(generation),
            "generation_p50": statistics.median(generation),
            "generation_p90": percentile(generation, 0.90),
            "generation_p95": percentile(generation, 0.95),
            "generation_p99": percentile(generation, 0.99),
            "total_pipeline_mean": statistics.fmean(total),
            "total_pipeline_p50": statistics.median(total),
            "total_pipeline_p90": percentile(total, 0.90),
            "total_pipeline_p95": percentile(total, 0.95),
            "total_pipeline_p99": percentile(total, 0.99),
        },
        "memory": {
            "peak_cuda_allocated_mb": max(float(row["cuda"]["peak_qwen_allocated_mb"]) for row in rows),
            "peak_cuda_reserved_mb": max(float(row["cuda"]["peak_qwen_reserved_mb"]) for row in rows),
            "max_allocated_after_qwen_mb": max(float(row["cuda"]["allocated_after_qwen_mb"]) for row in rows),
            "max_reserved_after_qwen_mb": max(float(row["cuda"]["reserved_after_qwen_mb"]) for row in rows),
            "oom": 0,
            "cpu_offload": False,
        },
        "token_ceiling": {
            "count": len(ceilings),
            "percentage": 100 * len(ceilings) / len(rows),
            "answerability_breakdown": dict(by_answerability),
            "subgroup_tag_breakdown_nonexclusive": dict(by_subgroup),
            "finish_reason_available": False,
            "interpretation": "Exact 64-token diagnostic; natural stop and length termination cannot be distinguished by the frozen runner.",
        },
        "failed_requests": 0,
        "blank_outputs": sum(bool(row["blank"]) for row in rows),
        "quality_retries": 0,
        "infrastructure_retries": 0,
        "Qwen_calls": 1091,
        "external_calls": 0,
        "gold_loaded": False,
    }
    write_json(TELEMETRY, telemetry)
    lock = {
        "schema_version": 1,
        "status": "A3_V2_FULL1091_RAW_LOCKED_BEFORE_EXTERNAL_EVALUATOR",
        "created_utc": now(),
        "rows": 1091,
        "unique_samples": 1091,
        "missing": 0,
        "duplicates": 0,
        "answerable": 847,
        "unanswerable": 244,
        "raw_sha256": sha_file(RAW),
        "runs_sha256": sha_file(RUNS),
        "telemetry_sha256": sha_file(TELEMETRY),
        "retrieval_raw_sha256": sha_file(RETRIEVAL_RAW),
        "retrieval_lock_commit": retrieval_commit,
        "population_manifest_sha256": sha_file(MANIFEST),
        "execution_config_sha256": sha_file(EXECUTION_CONFIG),
        "qa_generation_config_sha256": qa_config_sha,
        "runner_sha256": sha_file(Path(__file__)),
        "Qwen_calls": 1091,
        "calls_per_query": 1,
        "quality_retries": 0,
        "infrastructure_retries": 0,
        "gold_loaded": False,
        "external_calls": 0,
        "external_evaluator_authorized": False,
        "protocol_violation": False,
    }
    write_json(LOCK, lock)
    append_jsonl(RUNS, {"event": "run_completed", "utc": now(), "rows": 1091, "raw_sha256": lock["raw_sha256"]})
    # RUNS changed after the first lock serialization; refresh the final runs hash.
    lock["runs_sha256"] = sha_file(RUNS)
    write_json(LOCK, lock)
    print(json.dumps(lock, indent=2), flush=True)


if __name__ == "__main__":
    main()
