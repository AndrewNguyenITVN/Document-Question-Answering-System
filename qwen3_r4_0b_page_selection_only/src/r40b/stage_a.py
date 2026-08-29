from __future__ import annotations

import hashlib
import statistics
import time

from .config import R4, R4_COHORT, SCREEN_CONFIG, STAGE_A_FINAL, STAGE_A_GATE, STAGE_A_SCREEN, STAGE_A_TELEMETRY, VALIDATION_INPUTS
from .io_utils import now_utc, read_json, read_jsonl, sha256_file, write_json, write_jsonl
from .parser import parse_select, pathological_repetition
from .reader import PageSelectionReader


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    position = 0.95 * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _summary(values: list[float]) -> dict:
    return {
        "mean_ms": statistics.fmean(values) if values else None,
        "median_ms": statistics.median(values) if values else None,
        "p95_ms": _p95(values) if values else None,
        "max_ms": max(values) if values else None,
    }


def _gate(screen_rows: list[dict], final_rows: list[dict], lifecycle: list[dict]) -> dict:
    valid_finals = [row for row in final_rows if row["status"] == "completed"]
    screen_lat = [row["telemetry"]["latency_ms"] for row in screen_rows if row["status"] == "completed"]
    final_lat = [row["telemetry"]["latency_ms"] for row in valid_finals]
    total_lat = [row["end_to_end_latency_ms"] for row in lifecycle]
    screen_summary, final_summary, total_summary = _summary(screen_lat), _summary(final_lat), _summary(total_lat)
    all_telemetry = [row["telemetry"] for row in screen_rows if row.get("telemetry")] + [row["telemetry"] for row in valid_finals]
    peak_alloc = max((row["peak_cuda_allocated_mib"] for row in all_telemetry), default=float("inf"))
    peak_reserved = max((row["peak_cuda_reserved_mib"] for row in all_telemetry), default=float("inf"))
    format_checks = {
        "screen_complete_20": len(screen_rows) == 20 and all(row["status"] == "completed" for row in screen_rows),
        "parser_valid_20": len(screen_rows) == 20 and all(row["parse"]["success"] for row in screen_rows),
        "blank_screen_zero": sum(not bool(row["raw_screen_output"].strip()) for row in screen_rows) == 0,
        "screen_ceiling_zero": sum(bool(row["telemetry"].get("token_ceiling_hit")) for row in screen_rows if row.get("telemetry")) == 0,
        "screen_repetition_zero": sum(bool(row["repetition_anomaly"]) for row in screen_rows) == 0,
        "invalid_or_duplicate_ranks_zero": all(not row["parse"]["errors"] for row in screen_rows),
        "semantic_repairs_zero": all(row["parse"]["semantic_repairs"] == 0 for row in screen_rows),
    }
    final_checks = {
        "final_complete_20": len(valid_finals) == 20,
        "blank_final_zero": sum(not bool(row["raw_final_output"].strip()) for row in valid_finals) == 0,
        "final_ceiling_zero": sum(bool(row["telemetry"]["token_ceiling_hit"]) for row in valid_finals) == 0,
        "final_repetition_zero": sum(bool(row["repetition_anomaly"]) for row in valid_finals) == 0,
        "exactly_two_calls_per_query": len(lifecycle) == 20 and all(row["qwen_calls"] == 2 for row in lifecycle),
    }
    hardware_checks = {
        "oom_zero": sum(bool(row.get("oom")) for row in all_telemetry) == 0,
        "cpu_offload_zero": all(not row.get("cpu_offload") for row in all_telemetry),
        "peak_allocated_under_10_5_gib": peak_alloc < 10.5 * 1024,
    }
    latency_checks = {
        "mean_screen_at_most_5000_ms": screen_summary["mean_ms"] is not None and screen_summary["mean_ms"] <= 5000,
        "mean_final_at_most_4000_ms": final_summary["mean_ms"] is not None and final_summary["mean_ms"] <= 4000,
        "mean_total_at_most_9000_ms": total_summary["mean_ms"] <= 9000,
        "p95_total_at_most_15000_ms": total_summary["p95_ms"] <= 15000,
    }
    format_pass = all(format_checks.values()) and all(final_checks.values())
    hardware_pass = all(hardware_checks.values())
    latency_pass = all(latency_checks.values())
    scientific_pass = format_pass and hardware_pass and latency_pass
    deployment_checks = {
        "scientific_pass": scientific_pass,
        "peak_allocated_under_10_gib": peak_alloc < 10 * 1024,
        "mean_screen_at_most_4000_ms": screen_summary["mean_ms"] is not None and screen_summary["mean_ms"] <= 4000,
        "mean_final_at_most_3000_ms": final_summary["mean_ms"] is not None and final_summary["mean_ms"] <= 3000,
        "mean_total_at_most_7000_ms": total_summary["mean_ms"] <= 7000,
        "p95_total_at_most_11000_ms": total_summary["p95_ms"] <= 11000,
    }
    if not format_pass:
        failure = "R4_0B_FAIL_FORMAT"
    elif not hardware_pass:
        failure = "R4_0B_FAIL_HARDWARE"
    elif not latency_pass:
        failure = "R4_0B_FAIL_LATENCY"
    else:
        failure = None
    return {
        "schema_version": 1,
        "created_utc": now_utc(),
        "format": {"pass": format_pass, "checks": format_checks},
        "final_lifecycle": {"pass": all(final_checks.values()), "checks": final_checks},
        "hardware": {"pass": hardware_pass, "checks": hardware_checks},
        "latency": {"pass": latency_pass, "checks": latency_checks},
        "scientific_feasibility_pass": scientific_pass,
        "deployment_target": {"pass": all(deployment_checks.values()), "checks": deployment_checks},
        "failure_decision_if_stop": failure,
        "stage_b_authorized": scientific_pass,
        "telemetry_summary": {
            "screen": screen_summary,
            "final": final_summary,
            "total": total_summary,
            "lifecycle_peak_cuda_allocated_mib": peak_alloc,
            "lifecycle_peak_cuda_reserved_mib": peak_reserved,
        },
    }


def run_stage_a() -> dict:
    if not SCREEN_CONFIG.is_file():
        raise RuntimeError("screen config must exist before Qwen generation")
    cohort = read_json(R4_COHORT)
    safe = {row["sample_id"]: row for row in read_jsonl(VALIDATION_INPUTS)}
    reader = PageSelectionReader()
    screen_rows, final_rows, lifecycle = [], [], []
    for case in cohort["samples"]:
        sample_id = case["sample_id"]
        source = safe[sample_id]
        if hashlib.sha256(source["question"].encode("utf-8")).hexdigest() != case["question_sha256"]:
            raise RuntimeError(f"question hash drift: {sample_id}")
        if source["five_pages"] != case["five_test_pages"]:
            raise RuntimeError(f"five-page input drift: {sample_id}")
        image_paths = [page["image_path"] for page in source["five_pages"]]
        total_started = time.perf_counter()
        raw_screen, screen_tel = reader.screen(source["question"], image_paths)
        parsed = parse_select(raw_screen)
        repetition = pathological_repetition(raw_screen)
        screen_row = {
            "sample_id": sample_id,
            "technical_only": True,
            "five_page_ids": source["persisted_c5_pages"],
            "five_page_hashes": [page["image_sha256"] for page in source["five_pages"]],
            "raw_screen_output": raw_screen,
            "parse": parsed.as_dict(),
            "repetition_anomaly": repetition,
            "status": "completed",
            "telemetry": screen_tel,
        }
        screen_rows.append(screen_row)
        qwen_calls = 1
        final_complete = False
        if parsed.success and not repetition and not screen_tel["token_ceiling_hit"] and raw_screen.strip():
            selected_set = set(parsed.selected_ranks)
            selected_pages = [page for page in source["five_pages"] if int(page["c5_rank"][1:]) in selected_set]
            selected_paths = [page["image_path"] for page in selected_pages]
            raw_final, final_tel = reader.final(source["question"], selected_paths)
            qwen_calls += 1
            final_complete = True
            final_rows.append({
                "sample_id": sample_id,
                "technical_only": True,
                "selected_c5_ranks": [page["c5_rank"] for page in selected_pages],
                "selected_page_ids": [page["page_idx_zero_based"] for page in selected_pages],
                "selected_page_hashes": [page["image_sha256"] for page in selected_pages],
                "image_count": len(selected_pages),
                "raw_final_output": raw_final,
                "repetition_anomaly": pathological_repetition(raw_final),
                "status": "completed",
                "telemetry": final_tel,
            })
        lifecycle.append({
            "sample_id": sample_id,
            "qwen_calls": qwen_calls,
            "screen_complete": True,
            "parser_success": parsed.success,
            "final_complete": final_complete,
            "end_to_end_latency_ms": round((time.perf_counter() - total_started) * 1000, 2),
        })
        write_jsonl(STAGE_A_SCREEN, screen_rows)
        write_jsonl(STAGE_A_FINAL, final_rows)
        print(f"R4.0B-A {len(screen_rows):02d}/20 {sample_id} parse={parsed.success} calls={qwen_calls} screen_ms={screen_tel['latency_ms']}", flush=True)
    telemetry = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "technical_only": True,
        "environment": reader.environment,
        "model_load": reader.load_telemetry,
        "lifecycle": lifecycle,
        "screen_config_sha256": sha256_file(SCREEN_CONFIG),
        "answer_correctness_inspected": False,
    }
    write_json(STAGE_A_TELEMETRY, telemetry)
    gate = _gate(screen_rows, final_rows, lifecycle)
    old = read_json(R4 / "outputs" / "r4_technical_telemetry.json")
    old_values = [row["screen"]["latency_ms"] for row in old["lifecycle"]]
    old_summary = _summary(old_values)
    new = gate["telemetry_summary"]["screen"]
    gate["frozen_R4_comparison"] = {
        "R4_screen": old_summary,
        "R4_0B_screen": new,
        "delta_R4_0B_minus_R4_ms": {
            "mean": new["mean_ms"] - old_summary["mean_ms"],
            "median": new["median_ms"] - old_summary["median_ms"],
            "p95": new["p95_ms"] - old_summary["p95_ms"],
        },
        "R4_rerun": False,
    }
    write_json(STAGE_A_GATE, gate)
    return gate
