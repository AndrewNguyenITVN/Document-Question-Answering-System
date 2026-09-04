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

import psutil


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
SUBSET = HERE / "hardware_benchmark_100.json"
CONFIG = HERE / "HARDWARE_BENCHMARK_CONFIG.json"
POPULATION = HERE / "FULL1091_POPULATION_MANIFEST.json"
RETRIEVAL = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
OUTPUT = HERE / "HARDWARE_TELEMETRY.jsonl"
SUMMARY = HERE / "WARM_BENCHMARK_SUMMARY.json"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = (
    Path.home()
    / ".cache"
    / "huggingface"
    / "hub"
    / "models--Qwen--Qwen3-VL-8B-Instruct"
    / "snapshots"
    / QWEN_REVISION
)
ARMS = ("A0", "A3", "A3_V2")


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
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def percentile(values: list[float], fraction: float) -> float:
    return sorted(values)[max(0, math.ceil(fraction * len(values)) - 1)]


def stats(values: list[float]) -> dict[str, float]:
    return {
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "p90": percentile(values, 0.90),
        "p95": percentile(values, 0.95),
        "p99": percentile(values, 0.99),
        "min": min(values),
        "max": max(values),
    }


def verify_committed(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True
    ).strip()
    require(bool(commit), f"No commit found for {relative}")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    # Git may materialize CRLF on Windows even when the committed JSON blob uses LF.
    # Compare parsed JSON so line-ending normalization cannot create a false drift.
    require(
        json.loads(committed.decode("utf-8")) == read_json(path),
        f"Committed JSON content drift for {relative}",
    )
    return commit


def main() -> None:
    branch = subprocess.check_output(
        ["git", "branch", "--show-current"], cwd=ROOT, text=True
    ).strip()
    require(branch == BRANCH, "Wrong branch")
    require(not SUMMARY.exists(), "Warm benchmark already finalized")
    subset_commit = verify_committed(SUBSET)
    config_commit = verify_committed(CONFIG)
    config = read_json(CONFIG)
    require(config["status"] == "FROZEN_BEFORE_HARDWARE_BENCHMARK", "Config not frozen")
    require(config["runner_sha256"] == sha_file(Path(__file__)), "Runner drift")
    require(config["subset_sha256"] == sha_file(SUBSET), "Subset drift")
    require(QWEN_SNAPSHOT.is_dir(), "Pinned Qwen snapshot unavailable")

    wanted = [row["sample_id"] for row in read_json(SUBSET)["rows"]]
    require(len(wanted) == len(set(wanted)) == 100, "Invalid hardware subset")
    wanted_set = set(wanted)
    population = {row["sample_id"]: row for row in read_json(POPULATION)["rows"] if row["sample_id"] in wanted_set}
    c3_rows = {row["sample_id"]: row for row in read_jsonl(C3) if row["sample_id"] in wanted_set}
    retrieval_rows = {row["sample_id"]: row for row in read_jsonl(RETRIEVAL) if row["sample_id"] in wanted_set}
    require(len(population) == len(c3_rows) == len(retrieval_rows) == 100, "Subset input mismatch")

    existing = read_jsonl(OUTPUT)
    warm_rows = [row for row in existing if row.get("event") == "warm_request"]
    expected = [(arm, sample_id) for arm in ARMS for sample_id in wanted]
    actual = [(row["arm"], row["sample_id"]) for row in warm_rows]
    require(actual == expected[: len(actual)], "Warm checkpoint order drift")

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from run_hybrid_v1_p1 import HybridQwenReader, _RssSampler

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
    process = psutil.Process(os.getpid())
    reader = HybridQwenReader(reader_config)
    require(not reader.cpu_offload, "Unexpected Qwen CPU offload")
    append_jsonl(
        OUTPUT,
        {
            "event": "warm_model_loaded",
            "utc": now(),
            "load": reader.load_telemetry,
            "environment": reader.environment,
            "existing_warm_requests": len(warm_rows),
            "subset_commit": subset_commit,
            "config_commit": config_commit,
        },
    )

    if not warm_rows:
        first = wanted[0]
        frozen_qa.answer(
            reader,
            "A0",
            c3_rows[first]["question"],
            c3_rows[first]["ordered_png_paths"],
            [],
        )
        append_jsonl(
            OUTPUT,
            {
                "event": "warmup_completed",
                "utc": now(),
                "arm": "A0",
                "sample_id": first,
                "quality_evaluated": False,
            },
        )

    completed = len(warm_rows)
    torch = reader.torch
    for global_index, (arm, sample_id) in enumerate(expected[completed:], start=completed):
        pop = population[sample_id]
        c3 = c3_rows[sample_id]
        retrieval = retrieval_rows[sample_id]
        require(pop["sample_id"] == c3["sample_id"] == retrieval["sample_id"], "Runtime identity mismatch")
        evidence_key = None if arm == "A0" else "A3_FROZEN" if arm == "A3" else "A3_V2"
        evidence = [] if evidence_key is None else retrieval["arms"][evidence_key]["accepted"]
        retrieval_ms = None
        rerank_ms = None
        if arm == "A3_V2":
            rerank_ms = float(retrieval["latency_ms"]["total_rerank_pack"])
            retrieval_ms = rerank_ms

        allocated_before = torch.cuda.memory_allocated() / 1024**2
        reserved_before = torch.cuda.memory_reserved() / 1024**2
        rss_before = process.memory_info().rss / 1024**2
        started = time.perf_counter()
        try:
            with _RssSampler() as rss:
                prediction, call = frozen_qa.answer(
                    reader, arm, c3["question"], c3["ordered_png_paths"], evidence
                )
        except Exception as exc:
            append_jsonl(
                OUTPUT,
                {
                    "event": "warm_request_failed",
                    "utc": now(),
                    "arm": arm,
                    "sample_id": sample_id,
                    "error": f"{type(exc).__name__}: {exc}",
                    "oom": "out of memory" in str(exc).casefold(),
                },
            )
            raise
        qwen_call_e2e = (time.perf_counter() - started) * 1000
        total = qwen_call_e2e + (retrieval_ms or 0.0)
        generated = int(call["generation_tokens"])
        row = {
            "event": "warm_request",
            "utc": now(),
            "sequence_index": global_index,
            "arm": arm,
            "sample_id": sample_id,
            "source_index": pop["source_index"],
            "answerable": pop["answerable"],
            "subgroup_tags": pop["subgroup_tags"],
            "generated_tokens": generated,
            "input_tokens": int(call["input_tokens"]),
            "tokens_per_second": generated / (float(call["latency_ms"]) / 1000),
            "output_sha256": text_sha(prediction),
            "latency_ms": {
                "visual_retrieval": None,
                "bge_retrieval": None,
                "rerank_pack_replayed_current_full_pass": rerank_ms,
                "qwen_generate": float(call["latency_ms"]),
                "qwen_call_e2e": qwen_call_e2e,
                "total_after_frozen_candidate_reuse": total,
            },
            "memory": {
                "cuda_allocated_before_mb": allocated_before,
                "cuda_reserved_before_mb": reserved_before,
                "cuda_peak_allocated_mb": float(call["peak_cuda_allocated_mb"]),
                "cuda_peak_reserved_mb": float(call["peak_cuda_reserved_mb"]),
                "cuda_allocated_after_mb": torch.cuda.memory_allocated() / 1024**2,
                "cuda_reserved_after_mb": torch.cuda.memory_reserved() / 1024**2,
                "cpu_rss_before_mb": rss_before,
                "cpu_peak_rss_mb": rss.peak / 1024**2,
                "cpu_rss_after_mb": process.memory_info().rss / 1024**2,
                "nvidia_smi_process_peak_mb": None,
            },
            "oom": False,
            "cpu_offload": False,
            "failure": False,
            "retry_count": 0,
            "quality_evaluated": False,
            "gold_loaded": False,
            "external_calls": 0,
            "latency_scope_note": config["latency_scope_note"],
        }
        append_jsonl(OUTPUT, row)
        completed += 1
        if completed % 10 == 0 or completed == len(expected):
            print(
                json.dumps(
                    {
                        "warm_completed": completed,
                        "total": len(expected),
                        "arm": arm,
                        "last_total_ms": round(total, 2),
                    }
                ),
                flush=True,
            )

    rows = [row for row in read_jsonl(OUTPUT) if row.get("event") == "warm_request"]
    require(len(rows) == 300, "Warm benchmark incomplete")
    summaries: dict[str, Any] = {}
    for arm in ARMS:
        arm_rows = [row for row in rows if row["arm"] == arm]
        require(len(arm_rows) == 100, f"Warm arm {arm} incomplete")
        summaries[arm] = {
            "requests": 100,
            "latency_ms": {
                "qwen_generate": stats([row["latency_ms"]["qwen_generate"] for row in arm_rows]),
                "qwen_call_e2e": stats([row["latency_ms"]["qwen_call_e2e"] for row in arm_rows]),
                "total_after_frozen_candidate_reuse": stats(
                    [row["latency_ms"]["total_after_frozen_candidate_reuse"] for row in arm_rows]
                ),
                "rerank_pack_current_full_pass": None
                if arm != "A3_V2"
                else stats(
                    [
                        row["latency_ms"]["rerank_pack_replayed_current_full_pass"]
                        for row in arm_rows
                    ]
                ),
                "visual_retrieval": "NOT_RERUN_FROZEN_C3_REUSED",
                "bge_retrieval": "NOT_RERUN_FROZEN_TOP20_REUSED",
            },
            "tokens_per_second": stats([row["tokens_per_second"] for row in arm_rows]),
            "memory": {
                "peak_cuda_allocated_mb": max(row["memory"]["cuda_peak_allocated_mb"] for row in arm_rows),
                "peak_cuda_reserved_mb": max(row["memory"]["cuda_peak_reserved_mb"] for row in arm_rows),
                "peak_cpu_rss_mb": max(row["memory"]["cpu_peak_rss_mb"] for row in arm_rows),
                "max_allocated_after_mb": max(row["memory"]["cuda_allocated_after_mb"] for row in arm_rows),
                "max_reserved_after_mb": max(row["memory"]["cuda_reserved_after_mb"] for row in arm_rows),
            },
            "oom": 0,
            "offload": False,
            "failures": 0,
            "retries": 0,
        }
    write_json(
        SUMMARY,
        {
            "schema_version": 1,
            "status": "WARM_SINGLE_REQUEST_BENCHMARK_COMPLETE",
            "purpose": "ENGINEERING_ONLY_NO_QUALITY_EVALUATION",
            "requests": 300,
            "warmup_calls": 1,
            "concurrency": 1,
            "model_load": reader.load_telemetry,
            "arms": summaries,
            "subset_sha256": sha_file(SUBSET),
            "config_sha256": sha_file(CONFIG),
            "telemetry_sha256": sha_file(OUTPUT),
            "gold_loaded": False,
            "external_calls": 0,
            "quality_evaluated": False,
            "measurement_limitations": [
                "Frozen C3 and BGE top20 candidates were reused and not rerun.",
                "A3-V2 rerank/pack latency is replayed per sample from the current-hardware full retrieval pass.",
                "nvidia-smi process peak was not sampled; exact PyTorch allocator peaks are reported.",
            ],
        },
    )
    del reader
    gc.collect()
    print(json.dumps(read_json(SUMMARY), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
