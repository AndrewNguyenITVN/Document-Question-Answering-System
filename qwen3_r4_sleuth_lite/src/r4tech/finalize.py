from __future__ import annotations

import math
import statistics
from collections import Counter

from .config import OUTPUTS, PROJECT
from .io_utils import now_utc, read_json, read_jsonl, sha256_file, write_json


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return math.nan
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)


def _summary(values: list[float]) -> dict:
    return {
        "n": len(values),
        "mean_ms": round(statistics.fmean(values), 2) if values else None,
        "median_ms": round(statistics.median(values), 2) if values else None,
        "p95_ms": round(_percentile(values, 0.95), 2) if values else None,
        "max_ms": round(max(values), 2) if values else None,
    }


def finalize() -> dict:
    population = read_json(OUTPUTS / "r4_technical_population.json")
    telemetry = read_json(OUTPUTS / "r4_technical_telemetry.json")
    screen_rows = read_jsonl(OUTPUTS / "r4_screen_technical_outputs.jsonl")
    final_rows = read_jsonl(OUTPUTS / "r4_final_technical_outputs.jsonl")
    direct_rows = read_jsonl(OUTPUTS / "r4_direct_c5_technical_outputs.jsonl")
    lifecycle = telemetry["lifecycle"]

    screen_complete = len(screen_rows)
    parser_valid = sum(int(row["parse"]["success"]) for row in screen_rows)
    screen_ceiling = sum(int(row["telemetry"]["token_ceiling_hit"]) for row in screen_rows)
    screen_blank = sum(int(not row["raw_screen_output"].strip()) for row in screen_rows)
    screen_repetition = sum(int(row["telemetry"]["repetition_anomaly"]) for row in screen_rows)
    invalid_ranks = sum(
        int(any("invalid page rank" in error for error in row["parse"]["errors"])) for row in screen_rows
    )
    duplicate_ranks = sum(
        int(any("duplicate selected page rank" in error for error in row["parse"]["errors"])) for row in screen_rows
    )
    silent_repairs = sum(row["parse"]["silent_repairs"] for row in screen_rows)
    page_counts_all = Counter(len(row["parse"]["selected_ranks"]) for row in screen_rows)
    clue_counts_all = Counter(len(row["parse"]["clues"]) for row in screen_rows)
    page_counts = Counter(len(row["parse"]["selected_ranks"]) for row in screen_rows if row["parse"]["success"])
    clue_counts = Counter(len(row["parse"]["clues"]) for row in screen_rows if row["parse"]["success"])
    more_counts = Counter(row["parse"]["more_than_3"] for row in screen_rows if row["parse"]["success"])

    final_complete = len(final_rows)
    final_ceiling = sum(int(row["telemetry"]["token_ceiling_hit"]) for row in final_rows)
    final_blank = sum(int(row["telemetry"]["blank_or_incomplete"]) for row in final_rows)
    final_repetition = sum(int(row["telemetry"]["repetition_anomaly"]) for row in final_rows)
    all_two_calls = len(lifecycle) == 20 and all(row["qwen_calls"] == 2 for row in lifecycle)

    screen_latency = _summary([row["telemetry"]["latency_ms"] for row in screen_rows])
    final_latency = _summary([row["telemetry"]["latency_ms"] for row in final_rows])
    total_latency = _summary([row["end_to_end_latency_ms"] for row in lifecycle])
    screen_peak_alloc = max(row["telemetry"]["peak_cuda_allocated_mib"] for row in screen_rows)
    screen_peak_reserved = max(row["telemetry"]["peak_cuda_reserved_mib"] for row in screen_rows)
    final_peak_alloc = max((row["telemetry"]["peak_cuda_allocated_mib"] for row in final_rows), default=math.inf)
    final_peak_reserved = max((row["telemetry"]["peak_cuda_reserved_mib"] for row in final_rows), default=math.inf)
    lifecycle_peak_alloc = max(screen_peak_alloc, final_peak_alloc)
    lifecycle_peak_reserved = max(screen_peak_reserved, final_peak_reserved)
    max_cpu_rss = max(
        [row["telemetry"]["cpu_peak_rss_mib"] for row in screen_rows]
        + [row["telemetry"]["cpu_peak_rss_mib"] for row in final_rows]
    )
    cpu_offload = bool(telemetry["environment"]["cpu_offload"])
    oom = any(row["screen"]["oom"] or (row["final"] and row["final"]["oom"]) for row in lifecycle)

    format_pass = all(
        [
            screen_complete == 20,
            parser_valid == 20,
            final_complete == 20,
            all_two_calls,
            invalid_ranks == 0,
            duplicate_ranks == 0,
            silent_repairs == 0,
            screen_ceiling == 0,
            screen_blank == 0,
            screen_repetition == 0,
            final_ceiling == 0,
            final_blank == 0,
            final_repetition == 0,
        ]
    )
    hardware_pass = not oom and not cpu_offload and lifecycle_peak_alloc < 10.5 * 1024
    scientific_latency_pass = all(
        [
            screen_latency["mean_ms"] <= 5000,
            final_latency["mean_ms"] <= 4000,
            total_latency["mean_ms"] <= 9000,
            total_latency["p95_ms"] <= 15000,
        ]
    )
    scientific_pass = format_pass and hardware_pass and scientific_latency_pass
    deployment_pass = scientific_pass and all(
        [
            lifecycle_peak_alloc < 10.0 * 1024,
            screen_latency["mean_ms"] <= 4000,
            final_latency["mean_ms"] <= 3000,
            total_latency["mean_ms"] <= 7000,
            total_latency["p95_ms"] <= 11000,
        ]
    )

    direct_latency = _summary([row["telemetry"]["latency_ms"] for row in direct_rows])
    direct_peak_alloc = max(row["telemetry"]["peak_cuda_allocated_mib"] for row in direct_rows)
    direct_peak_reserved = max(row["telemetry"]["peak_cuda_reserved_mib"] for row in direct_rows)
    direct_complete = len(direct_rows)
    direct_oom = any(row["telemetry"]["oom"] for row in direct_rows)
    direct_offload = any(row["telemetry"]["cpu_offload"] for row in direct_rows)
    direct_ceiling = sum(int(row["telemetry"]["token_ceiling_hit"]) for row in direct_rows)
    direct_blank = sum(int(row["telemetry"]["blank_or_incomplete"]) for row in direct_rows)
    direct_repetition = sum(int(row["telemetry"]["repetition_anomaly"]) for row in direct_rows)
    direct_pass = all(
        [
            direct_complete == 20,
            not direct_oom,
            not direct_offload,
            direct_ceiling == 0,
            direct_blank == 0,
            direct_repetition == 0,
        ]
    )

    if not format_pass:
        decision = "R4_TECH_GATE_FAIL_FORMAT"
    elif not hardware_pass:
        decision = "R4_TECH_GATE_FAIL_HARDWARE"
    elif not scientific_latency_pass:
        decision = "R4_TECH_GATE_FAIL_LATENCY"
    elif not direct_pass:
        decision = "R4_TECH_GATE_FAIL_DIRECT_C5"
    elif deployment_pass:
        decision = "R4_TECH_GATE_PASS_DEPLOYMENT"
    else:
        decision = "R4_TECH_GATE_PASS_RESEARCH_ONLY"

    direct_gate = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "technical_only": True,
        "complete": direct_complete,
        "required": 20,
        "calls_per_query": 1,
        "latency": direct_latency,
        "peak_cuda_allocated_mib": direct_peak_alloc,
        "peak_cuda_reserved_mib": direct_peak_reserved,
        "oom": direct_oom,
        "cpu_offload": direct_offload,
        "token_ceiling_hits": direct_ceiling,
        "blank_or_incomplete": direct_blank,
        "repetition_anomalies": direct_repetition,
        "pass": direct_pass,
    }
    gate = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "technical_only": True,
        "population_n": population["n"],
        "screen": {
            "complete": screen_complete,
            "parser_valid": parser_valid,
            "token_ceiling_hits": screen_ceiling,
            "blank_or_incomplete": screen_blank,
            "repetition_anomalies": screen_repetition,
            "invalid_rank_cases": invalid_ranks,
            "duplicate_rank_cases": duplicate_ranks,
            "silent_semantic_repairs": silent_repairs,
            "selected_page_count_distribution": {str(key): page_counts[key] for key in (1, 2, 3)},
            "selected_page_count_distribution_all_outputs": {str(key): page_counts_all[key] for key in (1, 2, 3)},
            "more_than_3": {"YES": more_counts["YES"], "NO": more_counts["NO"], "MISSING": screen_complete - sum(more_counts.values())},
            "clue_count_distribution": {str(key): clue_counts[key] for key in range(4)},
            "clue_count_distribution_all_outputs": {str(key): clue_counts_all[key] for key in range(4)},
            "output_token_distribution": {
                "min": min(row["telemetry"]["output_tokens"] for row in screen_rows),
                "median": statistics.median(row["telemetry"]["output_tokens"] for row in screen_rows),
                "max": max(row["telemetry"]["output_tokens"] for row in screen_rows),
            },
            "latency": screen_latency,
            "peak_cuda_allocated_mib": screen_peak_alloc,
            "peak_cuda_reserved_mib": screen_peak_reserved,
        },
        "final": {
            "complete": final_complete,
            "token_ceiling_hits": final_ceiling,
            "blank_or_incomplete": final_blank,
            "repetition_anomalies": final_repetition,
            "latency": final_latency,
            "peak_cuda_allocated_mib": final_peak_alloc,
            "peak_cuda_reserved_mib": final_peak_reserved,
        },
        "lifecycle": {
            "calls_per_query_exactly_2": all_two_calls,
            "latency": total_latency,
            "peak_cuda_allocated_mib": lifecycle_peak_alloc,
            "peak_cuda_reserved_mib": lifecycle_peak_reserved,
            "max_cpu_rss_mib": max_cpu_rss,
            "cpu_offload": cpu_offload,
            "oom": oom,
        },
        "scientific_feasibility": {
            "format_pass": format_pass,
            "hardware_pass": hardware_pass,
            "latency_pass": scientific_latency_pass,
            "pass": scientific_pass,
        },
        "deployment_acceptability": {"pass": deployment_pass},
        "direct_c5_pass": direct_pass,
        "decision": decision,
    }
    deviations = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "deviations": [],
        "automatic_tuning_performed": False,
        "final150_used": False,
        "evaluator_called": False,
        "quality_analysis_performed": False,
    }
    acceptance = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "decision": decision,
        "scientific_feasibility_pass": scientific_pass,
        "deployment_acceptability_pass": deployment_pass,
        "direct_c5_technical_pass": direct_pass,
        "next_milestone": "R4.1 — PREREGISTERED SLEUTH-LITE SCIENTIFIC EVALUATION" if scientific_pass and direct_pass else None,
        "stop_before_r4_1": True,
        "confirmations": {
            "no_final150_scientific_generation_or_evaluator": True,
            "no_quality_statistics_or_correctness_analysis": True,
            "same_qwen3_nf4_no_ocr_new_model_or_iterative_loop": True,
            "historical_and_deployment_artifacts_unchanged": True,
        },
    }
    write_json(OUTPUTS / "r4_direct_c5_technical_gate.json", direct_gate)
    write_json(OUTPUTS / "r4_sleuth_lite_technical_gate.json", gate)
    write_json(OUTPUTS / "r4_technical_deviations.json", deviations)
    write_json(OUTPUTS / "r4_technical_acceptance.json", acceptance)
    return {"gate": gate, "direct": direct_gate, "deviations": deviations, "acceptance": acceptance}
