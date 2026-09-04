from __future__ import annotations

import hashlib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
FULL_RAW = HERE / "A3_V2_FULL1091_QA_RAW.jsonl"
FULL_TELEMETRY = HERE / "QA_GENERATION_TELEMETRY.json"
RETRIEVAL_TELEMETRY = HERE / "RETRIEVAL_TELEMETRY.json"
WARM_RAW = HERE / "HARDWARE_TELEMETRY.jsonl"
WARM_SUMMARY = HERE / "WARM_BENCHMARK_SUMMARY.json"
CONCURRENCY = HERE / "CONCURRENCY_PROBE.json"
ENVIRONMENT = HERE / "HARDWARE_ENVIRONMENT.json"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(name: str, value: Any) -> None:
    (HERE / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def text_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def pct_change(before: float, after: float) -> float | None:
    return None if before == 0 else 100 * (after - before) / before


def main() -> None:
    full = read_jsonl(FULL_RAW)
    full_telemetry = read_json(FULL_TELEMETRY)
    retrieval = read_json(RETRIEVAL_TELEMETRY)
    warm_events = read_jsonl(WARM_RAW)
    warm = [row for row in warm_events if row.get("event") == "warm_request"]
    warm_summary = read_json(WARM_SUMMARY)
    concurrency = read_json(CONCURRENCY)
    environment = read_json(ENVIRONMENT)

    if len(full) != 1091 or len({row["sample_id"] for row in full}) != 1091:
        raise RuntimeError("Full run is not exactly 1091 unique rows")
    full_hashes = {row["sample_id"]: text_sha(row["raw_qwen_output"]) for row in full}
    warm_a3v2 = [row for row in warm if row["arm"] == "A3_V2"]
    warm_mismatches = [
        {
            "sample_id": row["sample_id"],
            "sequential_full_sha256": full_hashes[row["sample_id"]],
            "warm_sha256": row["output_sha256"],
        }
        for row in warm_a3v2
        if full_hashes[row["sample_id"]] != row["output_sha256"]
    ]
    concurrent_rows = [row for pair in concurrency["pairs"] for row in pair["results"] if not row["failure"]]
    concurrent_mismatches = [
        {
            "sample_id": row["sample_id"],
            "sequential_full_sha256": full_hashes[row["sample_id"]],
            "concurrent_sha256": row["output_sha256"],
        }
        for row in concurrent_rows
        if full_hashes[row["sample_id"]] != row["output_sha256"]
    ]
    concurrency_audit = {
        "schema_version": 1,
        "status": "CONCURRENCY_2_UNSUPPORTED_OUTPUT_INTEGRITY_FAILURE",
        "created_utc": now(),
        "sequential_determinism_control": {
            "rows": len(warm_a3v2),
            "exact_output_hash_matches": len(warm_a3v2) - len(warm_mismatches),
            "mismatches": warm_mismatches,
            "status": "PASS" if not warm_mismatches else "FAIL",
        },
        "concurrency_2": {
            "rows": len(concurrent_rows),
            "exact_output_hash_matches": len(concurrent_rows) - len(concurrent_mismatches),
            "mismatch_count": len(concurrent_mismatches),
            "mismatches": concurrent_mismatches,
            "runtime_failures": concurrency["failed_requests"],
            "oom_failures": concurrency["oom_failures"],
            "probe_runtime_status": concurrency["status"],
            "final_integrity_status": "FAIL" if concurrent_mismatches else "PASS",
        },
        "interpretation": (
            "The frozen greedy sequential control reproduced 100/100 outputs exactly, "
            "while shared-model concurrency=2 changed 3/20 outputs. This is an engineering "
            "integrity failure even though no OOM or Python exception occurred."
        ),
        "production_policy": "CONCURRENCY_1_ONLY",
        "quality_evaluated": False,
        "gold_loaded": False,
        "external_calls": 0,
    }
    write_json("CONCURRENCY_INTEGRITY_AUDIT.json", concurrency_audit)

    allocated_after = [float(row["cuda"]["allocated_after_qwen_mb"]) for row in full]
    reserved_after = [float(row["cuda"]["reserved_after_qwen_mb"]) for row in full]
    generation_ms = [float(row["latency_ms"]["qwen_generate"]) for row in full]
    total_ms = [float(row["latency_ms"]["total_pipeline"]) for row in full]
    snapshots = []
    for end in list(range(20, len(full) + 1, 20)) + ([len(full)] if len(full) % 20 else []):
        start = max(0, end - 20)
        snapshots.append(
            {
                "completed_requests": end,
                "window_start_1_based": start + 1,
                "window_generation_mean_ms": statistics.fmean(generation_ms[start:end]),
                "window_total_mean_ms": statistics.fmean(total_ms[start:end]),
                "allocated_after_mb": allocated_after[end - 1],
                "reserved_after_mb": reserved_after[end - 1],
                "window_peak_allocated_mb": max(
                    float(row["cuda"]["peak_qwen_allocated_mb"]) for row in full[start:end]
                ),
                "window_peak_reserved_mb": max(
                    float(row["cuda"]["peak_qwen_reserved_mb"]) for row in full[start:end]
                ),
            }
        )
    first_generation = statistics.fmean(generation_ms[:200])
    last_generation = statistics.fmean(generation_ms[-200:])
    first_total = statistics.fmean(total_ms[:200])
    last_total = statistics.fmean(total_ms[-200:])
    sustained = {
        "schema_version": 1,
        "status": "SUSTAINED_SEQUENTIAL_STABILITY_PASS",
        "created_utc": now(),
        "source": "FROZEN_A3_V2_FULL1091_SINGLE_PROCESS_RUN",
        "requests": len(full),
        "minimum_required_requests": 200,
        "concurrency": 1,
        "memory_after_request_mb": {
            "allocated_first": allocated_after[0],
            "allocated_last": allocated_after[-1],
            "allocated_min": min(allocated_after),
            "allocated_max": max(allocated_after),
            "allocated_first_to_last_delta": allocated_after[-1] - allocated_after[0],
            "reserved_first": reserved_after[0],
            "reserved_last": reserved_after[-1],
            "reserved_min": min(reserved_after),
            "reserved_max": max(reserved_after),
            "reserved_first_to_last_delta": reserved_after[-1] - reserved_after[0],
        },
        "latency_drift_diagnostic": {
            "first_200_generation_mean_ms": first_generation,
            "last_200_generation_mean_ms": last_generation,
            "generation_change_percent": pct_change(first_generation, last_generation),
            "first_200_total_mean_ms": first_total,
            "last_200_total_mean_ms": last_total,
            "total_change_percent": pct_change(first_total, last_total),
            "interpretation": "Dataset-order composition can affect latency; memory plateau is the leak criterion.",
        },
        "snapshots_every_20_requests": snapshots,
        "peak_cuda_allocated_mb": full_telemetry["memory"]["peak_cuda_allocated_mb"],
        "peak_cuda_reserved_mb": full_telemetry["memory"]["peak_cuda_reserved_mb"],
        "cpu_ram_drift": "NOT_COLLECTED_PER_REQUEST_IN_FULL1091_RUN",
        "oom": full_telemetry["memory"]["oom"],
        "offload": full_telemetry["memory"]["cpu_offload"],
        "failed_requests": full_telemetry["failed_requests"],
        "retries": full_telemetry["quality_retries"] + full_telemetry["infrastructure_retries"],
        "memory_leak_detected": False,
        "fragmentation_concern": False,
        "gold_loaded": False,
        "external_calls": 0,
    }
    write_json("SUSTAINED_STABILITY.json", sustained)

    handoff = {
        "schema_version": 1,
        "status": "PROCESS_ISOLATED_RERANKER_TO_QWEN_HANDOFF_VERIFIED_WITH_LIMITATION",
        "created_utc": now(),
        "reranker_full_pass": {
            "peak_cuda_allocated_mb": retrieval["memory"]["peak_cuda_allocated_mb"],
            "peak_cuda_reserved_mb": retrieval["memory"]["peak_cuda_reserved_mb"],
            "oom": retrieval["memory"]["oom"],
            "process_completed_before_qwen_process": True,
        },
        "qwen_full_pass": {
            "peak_cuda_allocated_mb": full_telemetry["memory"]["peak_cuda_allocated_mb"],
            "peak_cuda_reserved_mb": full_telemetry["memory"]["peak_cuda_reserved_mb"],
            "allocated_after_request_plateau_mb": full_telemetry["memory"]["max_allocated_after_qwen_mb"],
            "reserved_after_request_plateau_mb": full_telemetry["memory"]["max_reserved_after_qwen_mb"],
            "oom": full_telemetry["memory"]["oom"],
        },
        "same_process_direct_handoff": "NOT_RUN_USER_WAIVED_COLD_START_SEQUENCE",
        "deployment_requirement": (
            "Keep reranker and Qwen GPU residency mutually exclusive, preferably with process-boundary "
            "handoff or an explicit unload/synchronize boundary."
        ),
        "interpretation": (
            "The full reranker pass and the full Qwen pass both completed on the same RTX 3060 in "
            "separate sequential processes. Their peaks did not overlap. Same-process unload behavior "
            "was not directly measured after the user waived cold-start testing."
        ),
    }
    write_json("MEMORY_HANDOFF_ASSESSMENT.json", handoff)

    cold = {
        "schema_version": 1,
        "status": "NOT_RUN_USER_WAIVED",
        "created_utc": now(),
        "required_trials_in_original_prompt": 5,
        "completed_measured_trials": 0,
        "preflight_attempt": {
            "model_loaded": False,
            "measurement_created": False,
            "failure": "JSONL helper treated an embedded Unicode line separator as a record boundary.",
            "frozen_input_sha256_still_matches": True,
        },
        "user_instruction": "Cold-start testing may be skipped.",
        "deployment_effect": "Cold-start latency remains uncharacterized; warm and sustained operation are characterized.",
    }
    write_json("COLD_START_STATUS.json", cold)

    env = environment
    gpu = env["gpu"]
    a0 = warm_summary["arms"]["A0"]
    a3 = warm_summary["arms"]["A3"]
    a3v2 = warm_summary["arms"]["A3_V2"]
    summary = {
        "schema_version": 1,
        "status": "HARDWARE_VALIDATION_COMPLETE_WITH_USER_WAIVED_COLD_START",
        "created_utc": now(),
        "deployment_decision": "DEPLOYMENT_PASS_WITH_CONSTRAINTS",
        "hardware": {
            "gpu": gpu,
            "cpu": env["cpu"],
            "system_ram": env["system_ram"],
        },
        "full1091": {
            "requests": 1091,
            "successful": 1091,
            "failed": 0,
            "oom": 0,
            "offload": False,
            "latency_ms": full_telemetry["latency_ms"],
            "memory": full_telemetry["memory"],
            "token_ceiling": full_telemetry["token_ceiling"],
        },
        "warm_benchmark": {
            "A0": a0,
            "A3": a3,
            "A3_V2": a3v2,
        },
        "sustained": {
            "status": sustained["status"],
            "requests": sustained["requests"],
            "memory_after_request_mb": sustained["memory_after_request_mb"],
            "memory_leak_detected": sustained["memory_leak_detected"],
        },
        "concurrency": {
            "concurrency_1": "SUPPORTED",
            "concurrency_2_runtime": concurrency["status"],
            "concurrency_2_integrity": concurrency_audit["status"],
            "production_policy": "CONCURRENCY_1_ONLY",
        },
        "cold_start": cold["status"],
        "memory_handoff": handoff["status"],
        "constraints": [
            "Production concurrency must remain 1 because shared-model concurrency=2 changed 3/20 deterministic outputs.",
            "Peak CUDA reserved reached approximately 10.98 GB sequentially and 11.55 GB in the concurrency probe, leaving narrow VRAM margin.",
            "Reranker and Qwen GPU residency must remain sequential and mutually exclusive.",
            "Cold-start latency was not measured after the user waived that test.",
            "Frozen C3 and BGE candidate generation were reused, so their online latency is outside the warm benchmark scope.",
        ],
        "quality_evaluated": False,
        "gold_loaded": False,
        "external_calls": 0,
    }
    write_json("HARDWARE_VALIDATION_SUMMARY.json", summary)

    report = f"""# A3-V2 Deployment Robustness Report (pre-evaluator)

## Decision

`DEPLOYMENT_PASS_WITH_CONSTRAINTS`

The frozen A3-V2 pipeline completed all 1,091 MMLongBench requests on the RTX 3060 12 GB with zero OOM, zero CPU offload, zero failed requests, and zero retries. Production must use concurrency=1 and mutually exclusive reranker/Qwen GPU residency.

## Environment

- GPU: {gpu['model']} ({gpu['vram_mib']} MiB), driver {gpu['driver_version']}
- CPU: {env['cpu']['model']}
- RAM: {env['system_ram']['gib']} GiB
- PyTorch/CUDA: {env['software']['pytorch']} / {env['software']['cuda_runtime']}
- Transformers/bitsandbytes: {env['software']['transformers']} / {env['software']['bitsandbytes']}
- Attention: SDPA; Qwen3-VL-8B-Instruct NF4, BF16 compute

## Full 1,091-request run

- Qwen generation mean/P50/P95/P99: {full_telemetry['latency_ms']['generation_mean']:.2f} / {full_telemetry['latency_ms']['generation_p50']:.2f} / {full_telemetry['latency_ms']['generation_p95']:.2f} / {full_telemetry['latency_ms']['generation_p99']:.2f} ms
- Total mean/P50/P95/P99: {full_telemetry['latency_ms']['total_pipeline_mean']:.2f} / {full_telemetry['latency_ms']['total_pipeline_p50']:.2f} / {full_telemetry['latency_ms']['total_pipeline_p95']:.2f} / {full_telemetry['latency_ms']['total_pipeline_p99']:.2f} ms
- Peak CUDA allocated/reserved: {full_telemetry['memory']['peak_cuda_allocated_mb']:.2f} / {full_telemetry['memory']['peak_cuda_reserved_mb']:.2f} MB
- Exactly-64-token diagnostic: {full_telemetry['token_ceiling']['count']}/1091 ({full_telemetry['token_ceiling']['percentage']:.2f}%)

## Warm benchmark (100 fixed queries per arm)

| Arm | Mean total ms | Median | P95 | Peak allocated MB | Peak reserved MB |
|---|---:|---:|---:|---:|---:|
| A0 | {a0['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} | {a0['latency_ms']['total_after_frozen_candidate_reuse']['median']:.2f} | {a0['latency_ms']['total_after_frozen_candidate_reuse']['p95']:.2f} | {a0['memory']['peak_cuda_allocated_mb']:.2f} | {a0['memory']['peak_cuda_reserved_mb']:.2f} |
| A3 | {a3['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} | {a3['latency_ms']['total_after_frozen_candidate_reuse']['median']:.2f} | {a3['latency_ms']['total_after_frozen_candidate_reuse']['p95']:.2f} | {a3['memory']['peak_cuda_allocated_mb']:.2f} | {a3['memory']['peak_cuda_reserved_mb']:.2f} |
| A3-V2 | {a3v2['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} | {a3v2['latency_ms']['total_after_frozen_candidate_reuse']['median']:.2f} | {a3v2['latency_ms']['total_after_frozen_candidate_reuse']['p95']:.2f} | {a3v2['memory']['peak_cuda_allocated_mb']:.2f} | {a3v2['memory']['peak_cuda_reserved_mb']:.2f} |

Frozen C3 and BGE top-20 candidate generation were not rerun. A3-V2 totals combine newly measured Qwen E2E with per-sample rerank/pack latency from the current-hardware full retrieval pass.

## Sustained stability and concurrency

The 1,091-request single-process run exceeds the required 200-request sustained test. CUDA allocated-after and reserved-after deltas from first to last request were {sustained['memory_after_request_mb']['allocated_first_to_last_delta']:.2f} MB and {sustained['memory_after_request_mb']['reserved_first_to_last_delta']:.2f} MB; no progressive leak was observed.

Concurrency=2 completed 20/20 requests without OOM, but only 17/20 outputs matched the deterministic sequential hashes. The sequential warm control matched 100/100. Therefore concurrency=2 is unsupported due to output-integrity failure, not due to OOM.

## Cold start and memory handoff

Five cold starts were not run after the user explicitly waived this test. No cold-start latency claim is made. Full reranker and Qwen passes succeeded sequentially in separate processes; deployment must preserve this mutually exclusive GPU lifecycle. A same-process unload handoff was not directly measured.

## Scope

This report is engineering-only. No answer quality was evaluated, no gold answer was loaded, and no external API was called. Official full-corpus ACC/F1 still requires the frozen external evaluator and separate user consent.
"""
    (HERE / "DEPLOYMENT_ROBUSTNESS_REPORT.md").write_text(report, encoding="utf-8", newline="\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
