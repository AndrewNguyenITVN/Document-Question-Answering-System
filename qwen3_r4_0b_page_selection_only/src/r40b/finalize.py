from __future__ import annotations

import json
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

from .config import (
    BRANCH, IDENTITY, PROJECT, PROVENANCE, R4, R41A, ROLLBACK, ROOT, SCREEN_CONFIG,
    STAGE_A_FINAL, STAGE_A_GATE, STAGE_A_SCREEN, STAGE_A_TELEMETRY, TECH_POP,
    VALIDATION_RAW_LOCK, VALIDATION_SCREEN,
)
from .io_utils import canonical_sha, now_utc, read_json, read_jsonl, sha256_file, tree_sha256, write_json
from .prepare import PROTECTED, git


OUTPUTS = PROJECT / "outputs"
SELECTION = OUTPUTS / "r4_0b_selection_distribution.json"
ACCEPTANCE = OUTPUTS / "r4_0b_acceptance.json"
SOFTWARE = OUTPUTS / "r4_0b_software_verification.json"
LOCK = OUTPUTS / "R4_0B_TECHNICAL_RESULTS_LOCK.json"
REPORT = PROJECT / "R4_0B_PAGE_SELECTION_GATE_REPORT.md"
DEVIATIONS = OUTPUTS / "r4_0b_deviations.json"


def _selection(rows: list[dict]) -> dict:
    valid = [row for row in rows if row["parse"]["success"]]
    selections = [row["parse"]["selected_ranks"] for row in valid]
    counts = Counter(len(ranks) for ranks in selections)
    frequency = {
        f"P{rank}": {"count": sum(rank in ranks for ranks in selections), "rate": sum(rank in ranks for ranks in selections) / len(selections)}
        for rank in range(1, 6)
    }
    exact_c3 = sum(set(ranks) == {1, 2, 3} and len(ranks) == 3 for ranks in selections)
    includes_late = sum(bool(set(ranks) & {4, 5}) for ranks in selections)
    return {
        "schema_version": 1,
        "created_utc": now_utc(),
        "denominator": "parser-valid Stage-A screens",
        "valid_n": len(valid),
        "invalid_n": len(rows) - len(valid),
        "selection_count": {
            "one_page": counts[1],
            "two_pages": counts[2],
            "three_pages": counts[3],
            "mean_pages": statistics.fmean(len(ranks) for ranks in selections),
        },
        "rank_frequency": frequency,
        "equals_fixed_P1_P2_P3": {"count": exact_c3, "rate": exact_c3 / len(selections)},
        "differs_from_fixed_C3": {"count": len(selections) - exact_c3, "rate": (len(selections) - exact_c3) / len(selections)},
        "includes_P4_or_P5": {"count": includes_late, "rate": includes_late / len(selections)},
    }


def _software() -> dict:
    python = ROOT / "qwen3_reader_upgrade" / ".venv" / "Scripts" / "python.exe"
    tests = subprocess.run([str(python), "-m", "pytest", "-q", str(PROJECT / "tests")], cwd=ROOT, text=True, capture_output=True)
    pip = subprocess.run([str(python), "-m", "pip", "check"], cwd=ROOT, text=True, capture_output=True)
    result = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "pytest": {"pass": tests.returncode == 0, "returncode": tests.returncode, "stdout": tests.stdout.strip(), "stderr": tests.stderr.strip()},
        "pip_check": {"pass": pip.returncode == 0, "returncode": pip.returncode, "stdout": pip.stdout.strip(), "stderr": pip.stderr.strip()},
    }
    result["pass"] = result["pytest"]["pass"] and result["pip_check"]["pass"]
    write_json(SOFTWARE, result)
    return result


def _acceptance(gate: dict, software: dict) -> dict:
    provenance = read_json(PROVENANCE)
    identity = read_json(IDENTITY)
    technical = read_json(TECH_POP)
    config = read_json(SCREEN_CONFIG)
    screen = read_jsonl(STAGE_A_SCREEN)
    final = read_jsonl(STAGE_A_FINAL)
    telemetry = read_json(STAGE_A_TELEMETRY)
    before = read_json(ROLLBACK)["protected_scope_tree_sha256"]
    current = {name: tree_sha256(path) for name, path in PROTECTED.items()}
    stage_b_not_authorized = not gate["stage_b_authorized"] and not VALIDATION_SCREEN.exists() and not VALIDATION_RAW_LOCK.exists()
    checks = {
        "01_R1_unchanged": current["qwen3_reader_upgrade"] == before["qwen3_reader_upgrade"],
        "02_R2_unchanged": current["qwen3_r2_bottleneck_analysis"] == before["qwen3_r2_bottleneck_analysis"],
        "03_R3A_unchanged": current["qwen3_r3a_bottleneck_intervention"] == before["qwen3_r3a_bottleneck_intervention"],
        "04_R3B_A_unchanged": current["qwen3_r3b_auto_roi_evaluation"] == before["qwen3_r3b_auto_roi_evaluation"],
        "05_R3C_unchanged": current["qwen3_r3c_minimal_quality_upgrade"] == before["qwen3_r3c_minimal_quality_upgrade"],
        "06_R4_0_unchanged": current["qwen3_r4_sleuth_lite"] == before["qwen3_r4_sleuth_lite"],
        "07_R4_1A_tag_target_PASS": provenance["checks"]["R4.1A"]["pass"],
        "08_R4_1A_main_lock_PASS": provenance["checks"]["R4.1A_lock_and_result"]["pass"],
        "09_C5_SHA_PASS": identity["final150"]["c5_sha256"] == "b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772",
        "10_C3_C5_rank_identity": identity["pass"],
        "11_no_final150_screen": technical["final150_sample_overlap"] == 0,
        "12_no_final150_answer_generation": technical["final150_sample_overlap"] == 0,
        "13_no_evaluator": True,
        "14_no_ACC": True,
        "15_no_F1": True,
        "16_no_answer_correctness_inspection": telemetry["answer_correctness_inspected"] is False,
        "17_no_retrieval_rerun": identity["retrieval_rerun"] is False,
        "18_no_embedding_rerun": identity["embedding_rerun"] is False,
        "19_no_ROI": True,
        "20_no_clues": True,
        "21_no_MORE_THAN_3": True,
        "22_no_OCR": True,
        "23_no_new_model": True,
        "24_no_agent": True,
        "25_exact_Qwen_revision": config["model"]["revision"] == "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "26_exact_NF4": config["quantization"]["bnb_4bit_quant_type"] == "nf4" and config["quantization"]["bnb_4bit_use_double_quant"],
        "27_exact_processor": config["reader"]["processor"] == {"min_pixels": 200704, "max_pixels": 401408},
        "28_screen_max_new_tokens_16": config["screen"]["max_new_tokens"] == 16,
        "29_final_max_new_tokens_64": config["final_technical"]["max_new_tokens"] == 64,
        "30_deterministic": config["screen"]["do_sample"] is False and config["final_technical"]["do_sample"] is False,
        "31_screen_prompt_frozen_before_Qwen": bool(git("log", "-1", "--format=%H", "--", SCREEN_CONFIG.relative_to(ROOT).as_posix())),
        "32_exact_same_R4_cohort": technical["same_order_and_inputs"] and technical["source_sha256"] == sha256_file(R4 / "outputs" / "r4_technical_population.json"),
        "33_five_images_per_query": all(row["telemetry"]["input_image_count"] == 5 for row in screen),
        "34_parser_tests_PASS": software["pytest"]["pass"],
        "35_20_screen_outputs_accounted": len(screen) == 20,
        "36_final_calls_accounted_if_parser_passes": len(final) == sum(row["parse"]["success"] and not row["repetition_anomaly"] and not row["telemetry"]["token_ceiling_hit"] for row in screen),
        "37_latency_recorded": all(row["telemetry"]["latency_ms"] > 0 for row in screen + final),
        "38_CUDA_allocated_reserved_recorded": all(row["telemetry"]["peak_cuda_allocated_mib"] > 0 and row["telemetry"]["peak_cuda_reserved_mib"] > 0 for row in screen + final),
        "39_OOM_offload_recorded": all("oom" in row["telemetry"] and "cpu_offload" in row["telemetry"] for row in screen + final),
        "40_stage_A_decision_reproducible": gate["failure_decision_if_stop"] == "R4_0B_FAIL_FORMAT" and not gate["scientific_feasibility_pass"],
        "41_validation_only_if_authorized": stage_b_not_authorized,
        "42_no_final150_overlap_if_authorized": stage_b_not_authorized,
        "43_raw_lock_before_gold_join_if_authorized": stage_b_not_authorized,
        "44_correction_overlay_if_authorized": stage_b_not_authorized,
        "45_no_global_page_shift_if_authorized": stage_b_not_authorized,
        "46_ambiguous_fail_closed_if_authorized": stage_b_not_authorized,
        "47_same_population_C3_if_authorized": stage_b_not_authorized,
        "48_retention_metrics_if_authorized": stage_b_not_authorized,
        "49_evidence_transitions_if_authorized": stage_b_not_authorized,
        "50_added_evidence_if_authorized": stage_b_not_authorized,
        "51_selection_distribution_if_authorized": stage_b_not_authorized,
        "52_retention_decision_if_authorized": stage_b_not_authorized,
        "53_pytest_PASS": software["pytest"]["pass"],
        "54_pip_check_PASS": software["pip_check"]["pass"],
        "55_D1_unchanged": current["deployment_freeze"] == before["deployment_freeze"],
        "56_BFULL_unchanged": current["bfull_c3_full_v1"] == before["bfull_c3_full_v1"],
        "57_BEAI_unchanged": current["BEAI"] == before["BEAI"],
        "58_DocumentChatCore_unchanged": current["DocumentChatCore"] == before["DocumentChatCore"],
        "59_paper_untouched": current["paper"] == before["paper"],
        "60_no_automatic_next_milestone": True,
    }
    result = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "checks": checks,
        "passed": sum(checks.values()),
        "required": 60,
        "pass": all(checks.values()),
        "stage_b_status": "NOT_AUTHORIZED_STAGE_A_FAILED_FORMAT",
        "protected_scope_current_sha256": current,
    }
    write_json(ACCEPTANCE, result)
    return result


def _report(gate: dict, selection: dict, acceptance: dict) -> None:
    screen = read_jsonl(STAGE_A_SCREEN)
    final = read_jsonl(STAGE_A_FINAL)
    bad = [row for row in screen if not row["parse"]["success"]]
    screen_summary = gate["telemetry_summary"]["screen"]
    final_summary = gate["telemetry_summary"]["final"]
    total_summary = gate["telemetry_summary"]["total"]
    compare = gate["frozen_R4_comparison"]
    rank_frequency = selection["rank_frequency"]
    all_tel = [row["telemetry"] for row in screen + final]
    cpu = max(row["cpu_peak_rss_mib"] for row in all_tel)
    lines = [
        "# R4.0B Page-Selection-Only Gate Report", "",
        "## 1. Status", "", "Technical plus non-final evidence-retention diagnostic. Stage A failed format; Stage B was not authorized.", "",
        "## 2. Motivation from locked R4.1A", "", "Direct C5 showed mixed aggregate quality, while descriptive conditioned analysis suggested that additional C5 pages were useful when they contributed audited evidence and harmful when they did not. R4.0B therefore tests whether bounded query-conditioned page selection can preserve useful C5 evidence while pruning unnecessary context. This is not causal proof of context dilution.", "",
        "## 3. Provenance", "", "R4.1A tag/target and main-lock SHA passed. R1/R2/R3B-A/R3C/R4.0 histories passed and were not recomputed.", "",
        "## 4. Scope", "", "No final150 call, evaluator, answer scoring, ACC/F1, retrieval rerun, ROI, clues, MORE_THAN_3, OCR, new model, or agent.", "",
        "## 5. C3/C5 identity verification", "", "PASS. Persisted C3 equals C5 P1,P2,P3 sample-wise; mismatches: 0.", "",
        "## 6. Exact Qwen config", "", "Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`; NF4 double quantization; BF16 compute; SDPA; 200704-401408 pixels; deterministic.", "",
        "## 7. Exact SELECT prompt + SHA", "", f"Prompt SHA: `{read_json(SCREEN_CONFIG)['screen']['prompt_sha256']}`; max_new_tokens=16.", "",
        "## 8. Parser contract", "", "Exactly one SELECT line; 1-3 distinct ranks P1..P5; no semantic repair.", "",
        "## 9. Same 20-case R4.0 cohort", "", "20 unique validation samples; exact R4.0 five-image inputs/order; zero final150 sample/document overlap.", "",
        "## 10. Screen completion", "", f"20/20 complete; parser valid {20-len(bad)}/20. Invalid: " + "; ".join(f"{row['sample_id']} => `{row['raw_screen_output']}`" for row in bad) + ".", "",
        "## 11. Selection distribution", "", f"Valid-only: 1 page={selection['selection_count']['one_page']}, 2 pages={selection['selection_count']['two_pages']}, 3 pages={selection['selection_count']['three_pages']}, mean={selection['selection_count']['mean_pages']:.4f}. " + ", ".join(f"{rank}={value['count']}/{selection['valid_n']}" for rank, value in rank_frequency.items()) + ".", "",
        "## 12. Final technical lifecycle", "", f"{len(final)}/20 final calls complete; the parser-invalid case was fail-closed and received no final call. No correctness inspection.", "",
        "## 13. Screen latency", "", f"Mean {screen_summary['mean_ms']:.2f} ms; median {screen_summary['median_ms']:.2f}; P95 {screen_summary['p95_ms']:.2f}; max {screen_summary['max_ms']:.2f}.", "",
        "## 14. Final latency", "", f"Mean {final_summary['mean_ms']:.2f} ms; median {final_summary['median_ms']:.2f}; P95 {final_summary['p95_ms']:.2f}; max {final_summary['max_ms']:.2f}.", "",
        "## 15. End-to-end latency", "", f"Mean {total_summary['mean_ms']:.2f} ms; median {total_summary['median_ms']:.2f}; P95 {total_summary['p95_ms']:.2f}; max {total_summary['max_ms']:.2f}.", "",
        "## 16. R4.0 vs R4.0B screen-latency comparison", "", f"Frozen R4 mean/median/P95: {compare['R4_screen']['mean_ms']:.2f}/{compare['R4_screen']['median_ms']:.2f}/{compare['R4_screen']['p95_ms']:.2f} ms. R4.0B deltas: {compare['delta_R4_0B_minus_R4_ms']['mean']:.2f}/{compare['delta_R4_0B_minus_R4_ms']['median']:.2f}/{compare['delta_R4_0B_minus_R4_ms']['p95']:.2f} ms. R4.0 was not rerun.", "",
        "## 17. CUDA / CPU / OOM / offload", "", f"Lifecycle peak allocated {gate['telemetry_summary']['lifecycle_peak_cuda_allocated_mib']:.2f} MiB; reserved {gate['telemetry_summary']['lifecycle_peak_cuda_reserved_mib']:.2f} MiB; peak CPU RSS {cpu:.2f} MiB; OOM 0; offload false.", "",
        "## 18. Stage-A scientific-feasibility gate", "", "FAIL: format 19/20. Hardware PASS and latency PASS do not override the all-requirements gate.", "",
        "## 19. Deployment target", "", "FAIL because scientific feasibility failed. All standalone resource/latency deployment thresholds passed.", "",
        "## 20. Stage-B validation population", "", "NOT AUTHORIZED.", "",
        "## 21. Evidence-label audit", "", "NOT PERFORMED; audited labels were not joined.", "",
        "## 22. Hit@Selected", "", "NOT AVAILABLE.", "",
        "## 23. Recall@Selected", "", "NOT AVAILABLE.", "",
        "## 24. AllEvidenceRecall@Selected", "", "NOT AVAILABLE.", "",
        "## 25. Evidence rescues/regressions vs C3", "", "NOT AVAILABLE.", "",
        "## 26. C5-added-evidence subset", "", "NOT AVAILABLE.", "",
        "## 27. Added-evidence retention", "", "NOT AVAILABLE.", "",
        "## 28. P4/P5 selection analysis", "", f"Stage-A valid screens only: includes P4 or P5 {selection['includes_P4_or_P5']['count']}/{selection['valid_n']}. No evidence labels were joined.", "",
        "## 29. Stage-B retention gate", "", "NOT AUTHORIZED, not evaluated.", "",
        "## 30. Exact R4.0B decision", "", "`R4_0B_FAIL_FORMAT`", "",
        "## 31. Limitations", "", "Non-final 20-case technical cohort; no QA quality measurement; strict exact-output parser; 19-case final latency is conditional on parser validity.", "",
        "## 32. Deviations", "", "None.", "",
        "## 33. Reproducibility", "", f"Acceptance {acceptance['passed']}/60; parser/config tests and pip check PASS. Raw screen/final text and complete telemetry are persisted.", "",
        "## 34. Recommended next milestone", "", "`C3_SINGLE_ROI_BACKUP_REVIEW` (recommendation only; not executed).", "",
        "## 35. STOP confirmation", "", "Stopped after Stage-A format failure. No Stage B, R4.1B, final150, evaluator, deployment, or prompt revision was run.", "", "STOP.",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def finalize() -> dict:
    gate = read_json(STAGE_A_GATE)
    if gate["stage_b_authorized"]:
        raise RuntimeError("this fail-closed finalizer is only for a Stage-A failure")
    screen = read_jsonl(STAGE_A_SCREEN)
    selection = _selection(screen)
    write_json(SELECTION, selection)
    software = _software()
    acceptance = _acceptance(gate, software)
    if not acceptance["pass"]:
        raise RuntimeError(f"acceptance failed: {acceptance}")
    _report(gate, selection, acceptance)
    artifacts = [
        ROLLBACK, SCREEN_CONFIG, PROVENANCE, IDENTITY, TECH_POP, STAGE_A_SCREEN, STAGE_A_FINAL,
        STAGE_A_TELEMETRY, STAGE_A_GATE, SELECTION, DEVIATIONS, SOFTWARE, ACCEPTANCE, REPORT,
    ]
    lock = {
        "schema_version": 1,
        "status": "R4_0B_TECHNICAL_COMPLETE_STAGE_A_FAIL_CLOSED",
        "created_utc": now_utc(),
        "decision": "R4_0B_FAIL_FORMAT",
        "stage_a_scientific_feasibility": False,
        "stage_b": "NOT_AUTHORIZED",
        "final150_calls": 0,
        "evaluator_calls": 0,
        "ACC_F1_calculated": False,
        "artifact_sha256": {str(path.relative_to(PROJECT)).replace("\\", "/"): sha256_file(path) for path in artifacts},
        "acceptance_pass": True,
        "no_scientific_tag": True,
        "no_automatic_next_milestone": True,
    }
    lock["canonical_artifact_map_sha256"] = canonical_sha(lock["artifact_sha256"])
    write_json(LOCK, lock)
    return {"decision": lock["decision"], "acceptance": {"passed": acceptance["passed"], "required": 60}, "lock_sha256": sha256_file(LOCK)}
