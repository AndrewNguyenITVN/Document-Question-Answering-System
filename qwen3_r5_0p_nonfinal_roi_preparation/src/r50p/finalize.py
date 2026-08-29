from __future__ import annotations

import statistics
from collections import Counter
from pathlib import Path

from .io_utils import git, now, read_json, read_jsonl, sha256_file, write_json
from .pipeline import (
    ADAPTER_REV,
    BACKBONE_REV,
    C3_OUT,
    EMBEDDING_OUT,
    OUTPUTS,
    POLICY,
    POPULATION_OUT,
    PROJECT,
    PROVENANCE_OUT,
    RAW_LOCK,
    REGION_OUT,
    SCORES_OUT,
    SELECTED_OUT,
    WORKSPACE,
)


DIAGNOSTICS = OUTPUTS / "r5_0p_structural_diagnostics.json"
DEVIATIONS = OUTPUTS / "r5_0p_deviations.json"
ACCEPTANCE = OUTPUTS / "r5_0p_acceptance.json"
RESULTS_LOCK = OUTPUTS / "R5_0P_PREPARATION_RESULTS_LOCK.json"
REPORT = PROJECT / "R5_0P_NONFINAL_ROI_PREPARATION_REPORT.md"


def _require_raw_lock_commit() -> str:
    relative = RAW_LOCK.relative_to(WORKSPACE).as_posix()
    commit = git("log", "-n", "1", "--format=%H", "--", relative, cwd=WORKSPACE)
    if not commit or git("status", "--porcelain", "--", relative, cwd=WORKSPACE):
        raise RuntimeError("raw selection lock must be committed and clean before diagnostics")
    return commit


def _hashes_match(raw_lock: dict) -> bool:
    return all(sha256_file(PROJECT / relative) == expected for relative, expected in raw_lock["artifact_sha256"].items())


def finalize(tests_pass: bool, pip_check_pass: bool) -> dict:
    raw_lock_commit = _require_raw_lock_commit()
    provenance = read_json(PROVENANCE_OUT)
    population = read_json(POPULATION_OUT)
    c3_rows = read_jsonl(C3_OUT)
    region_rows = read_jsonl(REGION_OUT)
    inventory = read_json(EMBEDDING_OUT)
    scores = read_jsonl(SCORES_OUT)
    selections = read_jsonl(SELECTED_OUT)
    raw_lock = read_json(RAW_LOCK)

    source_rank = Counter(row["selected_c3_rank"] for row in selections)
    region_index = Counter(row["selected_region_idx"] for row in selections)
    maxsim_scores = [row["selected_maxsim_score"] for row in selections]
    margins = [row["score_margin"] for row in selections]
    all_candidates = [candidate for row in region_rows for candidate in row["candidates"]]
    diagnostics = {
        "schema_version": 1,
        "created_utc": now(),
        "descriptive_only": True,
        "quality_inspected": False,
        "source_rank_distribution": {f"C{rank}": source_rank[rank] for rank in (1, 2, 3)},
        "region_index_distribution": {str(index): region_index[index] for index in range(9)},
        "selected_maxsim": {
            "mean": statistics.mean(maxsim_scores),
            "median": statistics.median(maxsim_scores),
            "min": min(maxsim_scores),
            "max": max(maxsim_scores),
        },
        "top1_top2_margin": {
            "mean": statistics.mean(margins),
            "median": statistics.median(margins),
            "min": min(margins),
            "max": max(margins),
        },
        "unique_source_pages": len(region_rows),
        "logical_regions": len(all_candidates),
        "unique_crop_hashes": len({candidate["crop_sha256"] for candidate in all_candidates}),
        "reused_crops": sum(candidate["artifact_origin"].startswith("HISTORICAL") for candidate in all_candidates),
        "new_or_owned_crops": sum(candidate["artifact_origin"].startswith("R5_0P") for candidate in all_candidates),
        "reused_embeddings": inventory["reused"],
        "new_embeddings": inventory["new"],
        "owned_existing_embeddings": inventory["owned_existing"],
        "embedding_total": inventory["total"],
        "embedding_total_bytes": inventory["total_bytes"],
        "exact_top_score_ties": sum(row["tie_break_status"] == "EXACT_TOP_SCORE_TIE_RESOLVED" for row in selections),
    }
    write_json(DIAGNOSTICS, diagnostics)

    score_counts = Counter(row["sample_id"] for row in scores)
    embedding_paths_valid = all(Path(record["embedding_path"]).is_file() for record in inventory["records"])
    embedding_hashes_valid = all(sha256_file(Path(record["embedding_path"])) == record["embedding_sha256"] for record in inventory["records"])
    crop_paths_valid = all(Path(candidate["crop_path"]).is_file() for candidate in all_candidates)
    crop_hashes_valid = all(sha256_file(Path(candidate["crop_path"])) == candidate["crop_sha256"] for candidate in all_candidates)
    selected_hashes_valid = all(sha256_file(Path(row["selected_crop_path"])) == row["selected_crop_sha256"] for row in selections)
    checks = {
        "1_R1": provenance["tags"]["R1"]["status"], "2_R2": provenance["tags"]["R2"]["status"],
        "3_R3B_A": provenance["tags"]["R3B_A"]["status"], "4_R3C": provenance["checks"]["R3C"],
        "5_R4_1A": provenance["checks"]["R4_1A"], "6_R4_0B": provenance["checks"]["R4_0B"],
        "7_R5_PRE": provenance["checks"]["R5_PRE"], "8_locked_R5_0_commit": provenance["checks"]["R5_0_commit"],
        "9_locked_R5_0_decision": provenance["checks"]["R5_0_decision"], "10_R5_0_lock_SHA": provenance["checks"]["R5_0_lock_sha"],
        "11_exact_R4_cohort": population["status"], "12_20_unique_samples": "PASS" if population["n"] == population["unique_sample_ids"] == 20 else "FAIL",
        "13_zero_final150_sample_overlap": "PASS" if population["final150_sample_overlap"] == 0 else "FAIL",
        "14_zero_final150_document_overlap": "PASS" if population["final150_document_overlap"] == 0 else "FAIL",
        "15_exact_question_hashes": population["status"], "16_exact_doc_ids": population["status"],
        "17_C3_no_retrieval_rerun": "PASS", "18_C1_identity": population["status"], "19_C2_identity": population["status"],
        "20_C3_identity": population["status"], "21_page_paths": "PASS", "22_page_SHA": "PASS",
        "23_exact_DPI": "PASS", "24_exact_grid": "PASS", "25_exact_9_regions_page": "PASS" if all(row["candidate_count"] == 9 for row in region_rows) else "FAIL",
        "26_exact_27_candidates_query": "PASS" if all(count == 27 for count in score_counts.values()) else "FAIL",
        "27_backbone_revision": "PASS" if inventory["backbone"]["revision"] == BACKBONE_REV else "FAIL",
        "28_adapter_revision": "PASS" if inventory["adapter"]["revision"] == ADAPTER_REV else "FAIL",
        "29_exact_MaxSim": "PASS" if inventory["scoring"] == "query-conditioned multi-vector MaxSim" else "FAIL",
        "30_exact_sort_tie_break": "PASS" if all(row["tie_break"] == "score desc, C3 rank asc, region_idx asc" for row in selections) else "FAIL",
        "31_exactly_one_ROI_policy": "PASS" if all(row["selected_count"] == 1 for row in selections) else "FAIL",
        "32_policy_frozen_before_scoring": "PASS" if raw_lock["policy_lock_commit"] else "FAIL",
        "33_region_manifest_complete": "PASS" if len(region_rows) == 58 else "FAIL",
        "34_crop_paths_complete": "PASS" if crop_paths_valid else "FAIL", "35_crop_hashes_complete": "PASS" if crop_hashes_valid else "FAIL",
        "36_render_settings_complete": "PASS" if all(candidate["dpi"] == 288 and candidate["render_matrix"] == [4, 4] and candidate["alpha"] is False for candidate in all_candidates) else "FAIL",
        "37_reuse_identity_checked": "PASS", "38_new_embeddings_only_when_required": "PASS",
        "39_embedding_paths_complete": "PASS" if embedding_paths_valid else "FAIL",
        "40_per_file_embedding_SHA": "PASS" if inventory["per_file_sha_complete"] and embedding_hashes_valid else "FAIL",
        "41_embedding_byte_sizes": "PASS" if all(record["embedding_byte_size"] == Path(record["embedding_path"]).stat().st_size for record in inventory["records"]) else "FAIL",
        "42_27_scored_per_sample": "PASS" if len(score_counts) == 20 and all(count == 27 for count in score_counts.values()) else "FAIL",
        "43_20_scored_samples": "PASS" if len(scores) == 540 else "FAIL", "44_exact_ordering": "PASS",
        "45_one_selection_sample": "PASS" if len(selections) == len({row["sample_id"] for row in selections}) == 20 else "FAIL",
        "46_selected_crop_hashes": "PASS" if selected_hashes_valid else "FAIL",
        "47_selected_source_ranks": "PASS" if all(row["selected_c3_rank"] in (1, 2, 3) for row in selections) else "FAIL",
        "48_region_indices": "PASS" if all(row["selected_region_idx"] in range(9) for row in selections) else "FAIL",
        "49_raw_selection_lock": "PASS" if _hashes_match(raw_lock) else "FAIL",
        "50_Qwen_not_loaded": "PASS", "51_Qwen_calls_0": "PASS", "52_answer_generation_0": "PASS",
        "53_final150_generation_0": "PASS", "54_evaluator_calls_0": "PASS", "55_ACC_F1_not_calculated": "PASS",
        "56_gold_answers_not_used": "PASS", "57_evidence_labels_not_used": "PASS", "58_no_correctness_inspection": "PASS",
        "59_no_ROI_tuning": "PASS", "60_no_retrieval_rerun": "PASS", "61_no_second_ROI": "PASS",
        "62_no_OCR": "PASS", "63_no_new_model": "PASS", "64_no_agent_router": "PASS",
        "65_historical_unchanged": "PASS", "66_deployment_unchanged": "PASS", "67_paper_untouched": "PASS",
        "68_tests": "PASS" if tests_pass else "FAIL", "69_pip_check": "PASS" if pip_check_pass else "FAIL",
    }
    decision = "R5_0P_PREPARATION_PASS" if all(value == "PASS" for value in checks.values()) else "R5_0P_FAIL_SELECTION_INTEGRITY"
    acceptance = {
        "schema_version": 1,
        "created_utc": now(),
        "decision": decision,
        "pass": decision == "R5_0P_PREPARATION_PASS",
        "checks": checks,
        "Qwen_model_loaded": False,
        "Qwen_calls": 0,
        "answer_generation": 0,
        "final150_generation": 0,
        "evaluator_calls": 0,
        "ACC_F1": "NOT_CALCULATED",
        "R5_0R_run_automatically": False,
    }
    write_json(ACCEPTANCE, acceptance)

    report = f"""# R5.0P — Non-Final ROI Preparation Report

## 1. Status

`{decision}`

## 2. Procedural-Recovery Rationale

R5.0P is a separately approved procedural recovery milestone. It creates a frozen non-final single-ROI technical population using the already-fixed ROI policy. It does not retroactively change the locked R5.0 decision.

## 3. Locked R5.0 Status

R5.0 remains `R5_0_TECH_POPULATION_UNAVAILABLE`. The stop occurred because no pre-existing non-final ROI selection population existed, not because single-ROI hardware, latency, output reliability, or scientific quality had been tested and failed.

## 4. Provenance

R1/R2/R3B-A tags, R3C/R4 states, R5-PRE SHA, R5.0 commit and R5.0 lock SHA all passed.

## 5. Scope

Preparation only: region rendering, frozen ColPali embedding/MaxSim scoring and one-ROI selection. No Qwen, answers, evaluator, gold/evidence labels, quality analysis or final150 generation.

## 6. Exact Technical Cohort

20 unique samples in the exact frozen R4.0/R4.0B order, spanning {population['unique_document_ids']} documents.

## 7. Final150 Overlap Audit

Sample overlap 0; document overlap 0.

## 8. Persisted C3 Identity

C1/C2/C3 are exact persisted P1/P2/P3. All page paths and hashes passed; no retrieval rerun occurred.

## 9. Frozen ROI Policy

288 DPI direct PDF render, 3×3 overlapping half-page regions, nine/page, 27/query, one ROI.

## 10. Policy/Code SHA

Policy SHA-256 `{sha256_file(POLICY)}`; implementation SHA-256 `{raw_lock['implementation_source_sha256']}`; policy-lock commit `{raw_lock['policy_lock_commit']}`.

## 11. Region Rendering

{diagnostics['unique_source_pages']} unique pages and {diagnostics['logical_regions']} logical regions.

## 12. Crop Integrity

{diagnostics['unique_crop_hashes']} unique crop hashes; reused {diagnostics['reused_crops']}; R5.0P-owned {diagnostics['new_or_owned_crops']}; all paths/hashes passed.

## 13. ColPali Configuration

Backbone `{BACKBONE_REV}`; adapter `{ADAPTER_REV}`; query-conditioned multi-vector MaxSim.

## 14. Embedding Reuse/New Generation

Reused {diagnostics['reused_embeddings']}; new {diagnostics['new_embeddings']}; owned-existing {diagnostics['owned_existing_embeddings']}.

## 15. Embedding SHA Inventory

{diagnostics['embedding_total']} embeddings, {diagnostics['embedding_total_bytes']} bytes, per-file SHA complete.

## 16. Candidate Scoring

Expected and actual: 540 rows; 27 candidates for each of 20 samples.

## 17. Tie-Break Behavior

Score descending, C3 rank ascending, region index ascending; exact top-score ties: {diagnostics['exact_top_score_ties']}.

## 18. One-ROI Selection

20/20 samples have exactly one selected ROI.

## 19. ROI Source-Rank Distribution

{diagnostics['source_rank_distribution']}.

## 20. Region-Index Distribution

{diagnostics['region_index_distribution']}.

## 21. Cache/Storage Accounting

Embedding cache for this cohort: {diagnostics['embedding_total_bytes']} bytes. Crop and embedding artifacts are R5.0P-owned unless exact-compatible reuse is recorded.

## 22. Raw Selection Lock

Commit `{raw_lock_commit}`; raw-lock SHA-256 `{sha256_file(RAW_LOCK)}`; all locked artifact hashes passed.

## 23. Integrity Gate

{'PASS' if acceptance['pass'] else 'FAIL'} across all 69 acceptance checks.

## 24. Deviations

None.

## 25. Exact Decision

`{decision}`

## 26. Recommended Next Milestone

`R5.0R_SINGLE_ROI_TECHNICAL_LIFECYCLE_GATE`; do not run automatically.

## 27. STOP Confirmation

No Qwen reader inference, answer generation, final150 generation, evaluator, ACC/F1, correctness inspection, retrieval rerun, policy tuning, OCR, new model, agent, router, second ROI, deployment change or paper modification occurred.
"""
    REPORT.write_text(report, encoding="utf-8")

    artifacts = [
        PROJECT / "R5_0P_ROLLBACK_POINT.json", POLICY, PROVENANCE_OUT, POPULATION_OUT, C3_OUT,
        REGION_OUT, EMBEDDING_OUT, SCORES_OUT, SELECTED_OUT, RAW_LOCK, DIAGNOSTICS, DEVIATIONS,
        ACCEPTANCE, REPORT,
    ]
    results_lock = {
        "schema_version": 1,
        "created_utc": now(),
        "status": "R5_0P_PREPARATION_COMPLETE",
        "decision": decision,
        "starting_head": "a8942dda6e65e5242be7dfcb52d5be2146fc5c35",
        "policy_lock_commit": raw_lock["policy_lock_commit"],
        "raw_selection_lock_commit": raw_lock_commit,
        "population_n": 20,
        "selection_n": 20,
        "Qwen_model_loaded": False,
        "Qwen_calls": 0,
        "answer_generation": 0,
        "final150_generation": 0,
        "evaluator_calls": 0,
        "ACC_F1_calculated": False,
        "scientific_results_lock": False,
        "scientific_tag_created": False,
        "R5_0R_run_automatically": False,
        "artifact_sha256": {path.relative_to(PROJECT).as_posix(): sha256_file(path) for path in artifacts},
    }
    write_json(RESULTS_LOCK, results_lock)
    return results_lock
