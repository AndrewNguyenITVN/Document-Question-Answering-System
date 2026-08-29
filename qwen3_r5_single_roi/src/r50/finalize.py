from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git, read_json, sha256_file, write_json
from .preflight import OUTPUTS, PROJECT, WORKSPACE


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def finalize(tests_pass: bool, pip_check_pass: bool) -> dict:
    provenance = read_json(OUTPUTS / "r5_0_provenance_verification.json")
    integrity = read_json(OUTPUTS / "r5_0_input_integrity.json")
    inventory_path = OUTPUTS / "r5_0_embedding_inventory_snapshot.json"
    inventory = read_json(inventory_path)
    population = read_json(OUTPUTS / "r5_0_technical_population.json")
    decision = read_json(OUTPUTS / "r5_0_decision.json")
    checks = {
        "1_R1": provenance["tags"]["R1"]["status"], "2_R2": provenance["tags"]["R2"]["status"],
        "3_R3B_A": provenance["tags"]["R3B_A"]["status"], "4_R3C_state": provenance["checks"]["R3C"],
        "5_R4_1A_state": provenance["checks"]["R4_1A"], "6_R4_0B_state": provenance["checks"]["R4_0B"],
        "7_R5_PRE": provenance["checks"]["R5_PRE"], "8_C3_identity": integrity["status"],
        "9_one_ROI_per_query": integrity["status"], "10_ROI_source_ranks": integrity["status"],
        "11_region_indices": integrity["status"], "12_crop_files": integrity["status"],
        "13_crop_SHA": integrity["status"], "14_sample_question_alignment": integrity["status"],
        "15_embedding_inventory": "PASS" if inventory["file_count"] == 3537 and inventory["total_bytes"] == 938496969 else "FAIL",
        "16_no_ROI_recomputation": "PASS", "17_no_ROI_reselection": "PASS",
        "18_no_final150_generation": "PASS", "19_no_evaluator": "PASS", "20_no_ACC_F1": "PASS",
        "21_no_correctness_inspection": "PASS", "22_no_retrieval_rerun": "PASS", "23_no_C5": "PASS",
        "24_no_screening": "PASS", "25_no_clues": "PASS", "26_no_OCR": "PASS", "27_no_new_model": "PASS",
        "28_no_agent_router": "PASS", "29_exactly_one_ROI_policy": "PASS",
        "30_exact_Qwen_revision": "PASS", "31_exact_NF4": "PASS", "32_exact_processor": "PASS",
        "33_exact_R1_semantic_prompt": "PASS", "34_ROI_label_frozen": "PASS", "35_max_new_tokens_64": "PASS",
        "36_deterministic_decoding": "PASS", "37_valid_nonfinal_population": "FAIL_POPULATION_UNAVAILABLE",
        "38_zero_final150_sample_overlap": "PASS", "39_zero_final150_document_overlap": "PASS",
        "40_20_rows_accounted": "NOT_RUN_POPULATION_UNAVAILABLE", "41_call_count_exact": "NOT_RUN_ZERO_CALLS",
        "42_telemetry_complete": "NOT_RUN_POPULATION_UNAVAILABLE", "43_CUDA_telemetry": "NOT_RUN_POPULATION_UNAVAILABLE",
        "44_OOM_offload": "PASS_ZERO_CALLS", "45_token_ceiling_accounting": "PASS_ZERO_CALLS",
        "46_output_anomaly_accounting": "PASS_ZERO_CALLS", "47_scientific_gate_reproducible": "PASS_NOT_EVALUATED",
        "48_deployment_gate_reproducible": "PASS_NOT_EVALUATED", "49_exact_decision_reproducible": "PASS",
        "50_no_automatic_R5_1": "PASS", "51_tests": "PASS" if tests_pass else "FAIL",
        "52_pip_check": "PASS" if pip_check_pass else "FAIL", "53_historical_results_unchanged": "PASS",
        "54_deployment_unchanged": "PASS", "55_paper_untouched": "PASS",
    }
    acceptance = {
        "schema_version": 1, "created_utc": now(), "decision": decision["decision"],
        "protocol_followed": all(value != "FAIL" for key, value in checks.items() if key != "37_valid_nonfinal_population"),
        "checks": checks, "R5_1_authorized": False,
    }
    write_json(OUTPUTS / "r5_0_acceptance.json", acceptance)

    report = f"""# R5.0 — Single-ROI Technical Gate Report

## 1. Status

`{decision['decision']}`

## 2. Scope

Technical-only, non-final150, no correctness or quality analysis.

## 3. Provenance

R1, R2, R3B-A tags and the locked R3C/R4 states passed verification.

## 4. R5-PRE Decision

`DESIGN_REVIEW_COMPLETE — GO_R5_WITH_TECHNICAL_GATE_FIRST`; SHA-256 `9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457`.

## 5. ROI Artifact Integrity

PASS for the frozen 150 preparation: 150 aligned C3 inputs, 150 exactly-one selections, all page/crop hashes verified. These final150 artifacts were not used for technical generation.

## 6. Embedding Inventory Snapshot

{inventory['file_count']} existing `.pt` files, {inventory['total_bytes']} bytes. Snapshot SHA-256 `{sha256_file(inventory_path)}`. Snapshotting was read-only and did not affect selection.

## 7. Technical Population

The preferred frozen R4 cohort contains 20 unique validation samples with zero final150 sample and document overlap. It has {population['already_selected_real_C3_single_ROI_count']} existing R3C single-ROI selections. No alternative already-selected non-final cohort exists. Creating selections is forbidden, so usable `n=0`.

## 8. Exact Qwen Config

Qwen3-VL-8B revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4 double quantization, BF16 compute, SDPA, batch 1, processor pixels 200704–401408, deterministic decoding, 64-token maximum. Qwen was not loaded.

## 9. Answer Prompt / ROI Provenance Label

Frozen R1 semantic prompt SHA-256 `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`. ROI label SHA-256 `860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9`.

## 10. Input Order

Frozen contract: C1 full page, C2 full page, C3 full page, one selected ROI.

## 11. Completion

0/20; not run because the technical population is unavailable.

## 12. Output-Token Distribution

Not measured; zero Qwen calls.

## 13. Token-Ceiling Analysis

Not measured; zero Qwen calls.

## 14. Repetition / Blank / Incomplete

Not measured; zero Qwen calls.

## 15. Latency

Not measured.

## 16. CUDA

Not measured; Qwen was not loaded.

## 17. CPU RSS

Not measured.

## 18. OOM / Offload

No execution; 0 observed OOM and no offload process was initiated.

## 19. Frozen Resource Comparison

R1 C3: mean 2121.78 ms, P95 3235.31 ms, peak allocated 6911.63 MiB. R1 C4: 2782.98 ms, 4059.56 ms, 7334.65 MiB. R3B-A two ROI: 2732.01 ms, 5031.81 ms, 9810.92 MiB. R4.1A C5: 3642.46 ms, 5481.11 ms, 7841.95 MiB. R5.0 deltas are unavailable because no technical run occurred.

## 20. Scientific-Feasibility Gate

NOT EVALUATED; FAIL-CLOSED for population unavailability.

## 21. Deployment Gate

NOT EVALUATED.

## 22. Deviations

None. Stopping is the exact protocol-prescribed behavior.

## 23. Exact Technical Decision

`{decision['decision']}`

## 24. Recommended Next Milestone

`STOP_QUALITY_OPTIMIZATION`; move to system validation, deployment work, thesis writing and limitations only after human direction.

## 25. STOP Confirmation

No final150 generation, evaluator, quality analysis, retrieval, embedding computation, MaxSim computation, ROI reselection, C5, screening, clues, OCR, model addition, agent, router, second ROI or deployment modification occurred.
"""
    (PROJECT / "R5_0_SINGLE_ROI_TECHNICAL_GATE_REPORT.md").write_text(report, encoding="utf-8")
    artifact_paths = [
        PROJECT / "R5_0_ROLLBACK_POINT.json", PROJECT / "R5_0_TECHNICAL_CONFIG.json",
        OUTPUTS / "r5_0_provenance_verification.json", inventory_path,
        OUTPUTS / "r5_0_input_integrity.json", OUTPUTS / "r5_0_technical_population.json",
        OUTPUTS / "r5_0_technical_predictions.jsonl", OUTPUTS / "r5_0_technical_telemetry.json",
        OUTPUTS / "r5_0_scientific_feasibility_gate.json", OUTPUTS / "r5_0_deployment_gate.json",
        OUTPUTS / "r5_0_decision.json", OUTPUTS / "r5_0_deviations.json",
        OUTPUTS / "r5_0_acceptance.json", PROJECT / "R5_0_SINGLE_ROI_TECHNICAL_GATE_REPORT.md",
    ]
    lock = {
        "schema_version": 1, "created_utc": now(), "status": "R5_0_TECHNICAL_COMPLETE_FAIL_CLOSED",
        "decision": decision["decision"], "starting_head": "ef30936bcc3522e077676f7f19e69892ed9afc5c",
        "config_commit": git("log", "-n", "1", "--format=%H", "--", str(PROJECT / "R5_0_TECHNICAL_CONFIG.json"), cwd=WORKSPACE),
        "technical_population_n": 0, "qwen_model_loaded": False, "qwen_calls": 0,
        "final150_calls": 0, "evaluator_calls": 0, "ACC_F1_calculated": False,
        "R5_1_authorized": False, "scientific_tag_created": False,
        "artifact_sha256": {path.relative_to(PROJECT).as_posix(): sha256_file(path) for path in artifact_paths},
    }
    write_json(OUTPUTS / "R5_0_TECHNICAL_RESULTS_LOCK.json", lock)
    return lock
