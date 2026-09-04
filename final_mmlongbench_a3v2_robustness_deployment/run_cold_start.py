from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.util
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

import psutil


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
CONFIG = HERE / "COLD_START_CONFIG.json"
SUBSET = HERE / "hardware_benchmark_100.json"
POPULATION = HERE / "FULL1091_POPULATION_MANIFEST.json"
RETRIEVAL = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
PREPARED = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_prepared_evidence.jsonl"
OUTPUT = HERE / "COLD_START_TELEMETRY.jsonl"
SUMMARY = HERE / "COLD_START_SUMMARY.json"
HF = Path.home() / ".cache" / "huggingface" / "hub"
BGE_SNAPSHOT = HF / "models--BAAI--bge-m3" / "snapshots" / "5617a9f61b028005a4858fdac845db406aefb181"
RERANKER_SNAPSHOT = HF / "models--BAAI--bge-reranker-v2-m3" / "snapshots" / "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
QWEN_SNAPSHOT = HF / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def percentile(values: list[float], fraction: float) -> float:
    return sorted(values)[max(0, math.ceil(fraction * len(values)) - 1)]


def verify_committed_json(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True).strip()
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(json.loads(committed.decode("utf-8")) == read_json(path), f"Committed JSON drift: {relative}")
    return commit


def load_trial_inputs(trial: int) -> tuple[dict, dict, dict, dict]:
    sample_id = read_json(SUBSET)["rows"][trial]["sample_id"]
    pop = next(row for row in read_json(POPULATION)["rows"] if row["sample_id"] == sample_id)
    c3 = next(row for row in read_jsonl(C3) if row["sample_id"] == sample_id)
    prepared = next(row for row in read_jsonl(PREPARED) if row["sample_id"] == sample_id)
    frozen = next(row for row in read_jsonl(RETRIEVAL) if row["sample_id"] == sample_id)
    require(pop["sample_id"] == c3["sample_id"] == prepared["sample_id"] == frozen["sample_id"], "Trial identity drift")
    return pop, c3, prepared, frozen


def run_trial(trial: int) -> None:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    started_process = time.perf_counter()
    config = read_json(CONFIG)
    require(0 <= trial < config["trials"], "Invalid trial")
    require(config["runner_sha256"] == sha_file(Path(__file__)), "Cold-start runner drift")
    verify_committed_json(CONFIG)
    verify_committed_json(SUBSET)
    prior = [row for row in read_jsonl(OUTPUT) if row.get("event") == "cold_start" and row.get("trial") == trial]
    require(not prior, f"Trial {trial} already exists")
    pop, c3, prepared, frozen = load_trial_inputs(trial)

    sys.path.insert(0, str(HERE))
    import run_retrieval as current_retrieval
    sys.path.insert(0, str(ROOT / "a3_v2_structure_rerank_smoke"))
    import run_smoke as smoke
    frozen_retrieval_spec = importlib.util.spec_from_file_location(
        "a3_v2_frozen_retrieval_for_cold_start",
        ROOT / "a3_v2_independent_confirmation" / "run_retrieval.py",
    )
    require(frozen_retrieval_spec is not None and frozen_retrieval_spec.loader is not None, "Cannot load frozen retrieval module")
    frozen_retrieval = importlib.util.module_from_spec(frozen_retrieval_spec)
    frozen_retrieval_spec.loader.exec_module(frozen_retrieval)
    sys.path.insert(0, str(ROOT / "a3_v2_independent_confirmation"))
    import run_qa as frozen_qa
    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from core import normalized_text_sha
    from run_hybrid_v1_p1 import HybridQwenReader, _RssSampler

    process = psutil.Process(os.getpid())
    torch.manual_seed(20260904)
    torch.cuda.manual_seed_all(20260904)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.cuda.empty_cache()
    torch.cuda.synchronize()
    baseline = {
        "allocated_mb": torch.cuda.memory_allocated() / 1024**2,
        "reserved_mb": torch.cuda.memory_reserved() / 1024**2,
        "cpu_rss_mb": process.memory_info().rss / 1024**2,
    }

    with _RssSampler() as lifecycle_rss:
        records = current_retrieval.selected_records(prepared)
        chunks = current_retrieval.load_chunks({row["chunk_id"] for row in records})
        pages = current_retrieval.load_pages({pop["doc_id"]})
        bge_tokenizer = AutoTokenizer.from_pretrained(str(BGE_SNAPSHOT), local_files_only=True, use_fast=True)
        qwen_tokenizer = AutoTokenizer.from_pretrained(str(QWEN_SNAPSHOT), local_files_only=True, use_fast=True)
        ce_tokenizer = AutoTokenizer.from_pretrained(str(RERANKER_SNAPSHOT), local_files_only=True, use_fast=True)
        device = torch.device("cuda:0")
        torch.cuda.reset_peak_memory_stats()
        reranker_load_started = time.perf_counter()
        model = AutoModelForSequenceClassification.from_pretrained(
            str(RERANKER_SNAPSHOT), local_files_only=True, dtype=torch.float16, trust_remote_code=False
        ).to(device).eval()
        reranker_load_ms = (time.perf_counter() - reranker_load_started) * 1000
        reranker_load_peak = {
            "allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "reserved_mb": torch.cuda.max_memory_reserved() / 1024**2,
        }

        retrieval_started = time.perf_counter()
        candidates = []
        candidate_chunks = []
        for record in records:
            chunk = chunks[record["chunk_id"]]
            require(normalized_text_sha(str(chunk.get("text", ""))) == record["text_sha256"], "Candidate text drift")
            candidate_chunks.append(chunk)
            candidates.append(
                {
                    "chunk_id": record["chunk_id"],
                    "original_dense_rank": int(record["bge_rank"]),
                    "original_dense_score": float(record["bge_score"]),
                }
            )
        constructed = []
        for candidate, chunk in zip(candidates, candidate_chunks):
            constructed.extend(
                smoke.build_spans_for_candidate(
                    candidate,
                    chunk,
                    pages[(pop["doc_id"], int(chunk["page_idx"]))],
                    bge_tokenizer,
                )
            )
        spans = smoke.merge_exact_spans(constructed)
        ranked = frozen_retrieval.score_spans(c3["question"], spans, ce_tokenizer, model, device, torch)
        packed = frozen_retrieval.compact_packed(smoke.pack_spans(ranked, qwen_tokenizer))
        retrieval_ms = (time.perf_counter() - retrieval_started) * 1000
        require(packed["packed_content_sha256"] == frozen["arms"]["A3_V2"]["packed_content_sha256"], "Packed content mismatch")
        retrieval_peak = {
            "allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "reserved_mb": torch.cuda.max_memory_reserved() / 1024**2,
        }

        del model, ce_tokenizer, bge_tokenizer, chunks, pages, spans, ranked, constructed
        gc.collect()
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        after_reranker_release = {
            "allocated_mb": torch.cuda.memory_allocated() / 1024**2,
            "reserved_mb": torch.cuda.memory_reserved() / 1024**2,
            "cpu_rss_mb": process.memory_info().rss / 1024**2,
        }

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
        reader = HybridQwenReader(reader_config)
        require(not reader.cpu_offload, "Unexpected Qwen CPU offload")
        before_generation = {
            "allocated_mb": torch.cuda.memory_allocated() / 1024**2,
            "reserved_mb": torch.cuda.memory_reserved() / 1024**2,
            "cpu_rss_mb": process.memory_info().rss / 1024**2,
        }
        generation_started = time.perf_counter()
        prediction, call = frozen_qa.answer(
            reader,
            "A3_V2",
            c3["question"],
            c3["ordered_png_paths"],
            packed["accepted"],
        )
        generation_e2e_ms = (time.perf_counter() - generation_started) * 1000
        after_generation = {
            "allocated_mb": torch.cuda.memory_allocated() / 1024**2,
            "reserved_mb": torch.cuda.memory_reserved() / 1024**2,
            "cpu_rss_mb": process.memory_info().rss / 1024**2,
        }

    row = {
        "event": "cold_start",
        "utc": now(),
        "trial": trial,
        "sample_id": pop["sample_id"],
        "process_pid": os.getpid(),
        "latency_ms": {
            "process_to_measurement_start": baseline,
            "reranker_model_load": reranker_load_ms,
            "first_retrieval_rerank_pack": retrieval_ms,
            "qwen_model_load": reader.load_telemetry["model_load_ms"],
            "first_generation_kernel": float(call["latency_ms"]),
            "first_generation_e2e": generation_e2e_ms,
            "process_start_to_first_answer": (time.perf_counter() - started_process) * 1000,
        },
        "memory_handoff": {
            "before_reranker": baseline,
            "reranker_load_peak": reranker_load_peak,
            "reranker_retrieval_peak": retrieval_peak,
            "after_reranker_release": after_reranker_release,
            "before_qwen_generation": before_generation,
            "qwen_generation_peak": {
                "allocated_mb": float(call["peak_cuda_allocated_mb"]),
                "reserved_mb": float(call["peak_cuda_reserved_mb"]),
            },
            "after_qwen_generation": after_generation,
            "lifecycle_peak_cpu_rss_mb": lifecycle_rss.peak / 1024**2,
        },
        "generated_tokens": int(call["generation_tokens"]),
        "output_sha256": text_sha(prediction),
        "packed_content_sha256": packed["packed_content_sha256"],
        "packed_identity_matches_frozen": True,
        "oom": False,
        "offload": False,
        "failure": False,
        "retry_count": 0,
        "gold_loaded": False,
        "external_calls": 0,
        "quality_evaluated": False,
    }
    append_jsonl(OUTPUT, row)
    print(json.dumps(row, ensure_ascii=False), flush=True)


def summarize() -> None:
    rows = sorted(
        [row for row in read_jsonl(OUTPUT) if row.get("event") == "cold_start"],
        key=lambda row: row["trial"],
    )
    require(len(rows) == 5 and [row["trial"] for row in rows] == list(range(5)), "Five cold starts not complete")
    keys = (
        "reranker_model_load",
        "first_retrieval_rerank_pack",
        "qwen_model_load",
        "first_generation_kernel",
        "first_generation_e2e",
        "process_start_to_first_answer",
    )
    latency = {}
    for key in keys:
        values = [float(row["latency_ms"][key]) for row in rows]
        latency[key] = {"median": statistics.median(values), "min": min(values), "max": max(values)}
    write_json(
        SUMMARY,
        {
            "schema_version": 1,
            "status": "FIVE_CLEAN_COLD_STARTS_COMPLETE",
            "trials": 5,
            "latency_ms": latency,
            "memory_handoff": {
                "max_reranker_peak_allocated_mb": max(row["memory_handoff"]["reranker_retrieval_peak"]["allocated_mb"] for row in rows),
                "max_reranker_peak_reserved_mb": max(row["memory_handoff"]["reranker_retrieval_peak"]["reserved_mb"] for row in rows),
                "max_after_reranker_release_allocated_mb": max(row["memory_handoff"]["after_reranker_release"]["allocated_mb"] for row in rows),
                "max_after_reranker_release_reserved_mb": max(row["memory_handoff"]["after_reranker_release"]["reserved_mb"] for row in rows),
                "max_qwen_peak_allocated_mb": max(row["memory_handoff"]["qwen_generation_peak"]["allocated_mb"] for row in rows),
                "max_qwen_peak_reserved_mb": max(row["memory_handoff"]["qwen_generation_peak"]["reserved_mb"] for row in rows),
                "max_lifecycle_cpu_rss_mb": max(row["memory_handoff"]["lifecycle_peak_cpu_rss_mb"] for row in rows),
            },
            "oom": 0,
            "offload": False,
            "failures": 0,
            "retries": 0,
            "gold_loaded": False,
            "external_calls": 0,
            "quality_evaluated": False,
            "telemetry_sha256": sha_file(OUTPUT),
        },
    )
    print(json.dumps(read_json(SUMMARY), ensure_ascii=False, indent=2))


def orchestrate() -> None:
    config = read_json(CONFIG)
    require(config["runner_sha256"] == sha_file(Path(__file__)), "Cold-start runner drift")
    existing = {row["trial"] for row in read_jsonl(OUTPUT) if row.get("event") == "cold_start"}
    for trial in range(config["trials"]):
        if trial in existing:
            continue
        subprocess.run([sys.executable, str(Path(__file__)), "--trial", str(trial)], cwd=ROOT, check=True)
    summarize()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trial", type=int)
    args = parser.parse_args()
    if args.trial is None:
        orchestrate()
    else:
        run_trial(args.trial)
