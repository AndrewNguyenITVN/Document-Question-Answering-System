from __future__ import annotations

from datetime import datetime, timezone

from .config import (
    ABORTED, ANSWER_EVAL, COLPALI_ADAPTER, COLPALI_ADAPTER_REVISION, COLPALI_BACKBONE,
    COLPALI_BACKBONE_REVISION, EVALUATOR_PROMPT_SHA, EXTRACTION_PROMPT, POPULATION,
    PREREG, R1_MODEL_VERIFICATION, R1_PREREGISTERED, R1_TAG, R2_COMMIT, R2_EXTRACTED,
    R2_LOCK, R2_MANIFEST, R2_TAG, R3_FREEZE_COMMIT, ROLLBACK, ROOT, WORKSPACE,
)
from .io_utils import canonical_sha, read_json, sha256_file, write_json
from .prompts import ARM_A_PROTOCOL, EVIDENCE_PROTOCOL, SYNTHESIS_PROTOCOL, protocol_hash
from .provenance import git, verify_r2


def prepare() -> dict:
    provenance = verify_r2()
    if git("rev-parse", "HEAD") != R2_COMMIT:
        raise RuntimeError("R3A must start exactly at the R2 tag target")
    annotation = WORKSPACE / "qwen3_r3_failure_taxonomy" / "annotations" / "r3_annotations.jsonl"
    if annotation.exists():
        raise RuntimeError("R3.0 annotation file exists; R3A requires no human annotation")
    now = datetime.now(timezone.utc).isoformat()
    rollback = {
        "schema_version": 1,
        "created_utc": now,
        "r1_tag": R1_TAG,
        "r2_tag": R2_TAG,
        "r2_tag_target": R2_COMMIT,
        "current_starting_head": git("rev-parse", "HEAD"),
        "abandoned_r3_0_freeze_commit": R3_FREEZE_COMMIT,
        "safe_operational_research_baseline": "ColPali C3 -> Qwen3-VL-8B NF4",
        "no_automatic_merge": True,
    }
    write_json(ROLLBACK, rollback)
    aborted = {
        "schema_version": 1,
        "created_utc": now,
        "status": "ABORTED_BEFORE_HUMAN_ANNOTATION",
        "superseded_by": "R3A_AUTOMATED_BOTTLENECK_INTERVENTION_STUDY",
        "reason": "USER_CHOSE_AUTOMATED_INTERVENTION_DIAGNOSTIC",
        "r3_0_freeze_commit": R3_FREEZE_COMMIT,
        "human_labels_existed": False,
        "taxonomy_result_existed": False,
        "decision_existed": False,
        "historical_score_changed": False,
        "preparation_artifacts_deleted": False,
    }
    write_json(ABORTED, aborted)
    r1 = read_json(R1_PREREGISTERED)
    prereg = {
        "schema_version": 1,
        "created_utc": now,
        "milestone": "R3A AUTOMATED BOTTLENECK INTERVENTION STUDY",
        "scientific_status": ["SUPPLEMENTARY", "POST-CONFIRMATORY", "DIAGNOSTIC", "AUTOMATED INTERVENTION"],
        "r2_provenance": provenance,
        "population": {"path": str(POPULATION.relative_to(WORKSPACE)).replace("\\", "/"), "sha256": sha256_file(POPULATION), "qa": 150, "pdfs": 30, "exact_order": True},
        "baseline": {"name": "B0 frozen R2 Qwen3 gold-page Oracle", "raw_or_extracted_path": str(R2_EXTRACTED.relative_to(WORKSPACE)).replace("\\", "/"), "sha256": sha256_file(R2_EXTRACTED), "rerun": False, "acc": provenance["oracle_acc"], "f1": provenance["oracle_f1"]},
        "model": {"repository": r1["model"]["repository"], "revision": r1["model"]["revision"], "snapshot_verification_sha256": sha256_file(R1_MODEL_VERIFICATION)},
        "quantization": r1["quantization"],
        "reader": r1["reader"],
        "arm_a": {
            "name": "AUTO HIGH-RES ROI",
            "source_dpi": 288,
            "tile_generator": {"grid": "3x3 overlapping", "window_width_fraction": 0.5, "window_height_fraction": 0.5, "x_anchors": [0.0, 0.5, 1.0], "y_anchors": [0.0, 0.5, 1.0], "coordinate_semantics": "integer pixel bounds: left/top=floor(anchor*(size-window)); right/bottom=left/top+window; clamp to rendered page", "maximum_tiles_per_page": 9},
            "region_scorer": {"backbone": COLPALI_BACKBONE, "backbone_revision": COLPALI_BACKBONE_REVISION, "adapter": COLPALI_ADAPTER, "adapter_revision": COLPALI_ADAPTER_REVISION, "scoring": "M3DocRAG processor.score_multi_vector late-interaction MaxSim", "training": False, "ocr": False},
            "selection": {"maximum_roi_total": 2, "diversity": "maximum one ROI per page until all relevant pages represented where possible", "tie_break": ["score descending", "page_idx ascending", "region_idx ascending"], "single_page": "top-2 distinct ROI allowed"},
            "input": {"retain_all_exact_r2_gold_pages": True, "ordering": ARM_A_PROTOCOL["input_order"], "prompt_protocol": ARM_A_PROTOCOL, "prompt_sha256": protocol_hash(ARM_A_PROTOCOL)},
            "feasibility": {"page_plus_roi_counts": [[1, 2], [3, 2], [4, 2], [5, 2], [6, 2]], "failure_decision": "ARM_A_HARDWARE_INFEASIBLE", "no_rescue_changes": True},
        },
        "arm_b": {
            "name": "STRUCTURED EVIDENCE REASONING",
            "stages": 2,
            "page_extraction": {"one_gold_page_per_call": True, "prompt_protocol": EVIDENCE_PROTOCOL, "prompt_sha256": protocol_hash(EVIDENCE_PROTOCOL), "max_new_tokens": 96, "do_sample": False, "schema": {"relevant": "boolean", "evidence": ["short factual string"]}, "asks_for_final_answer": False, "chain_of_thought": False},
            "synthesis": {"page_images": False, "prompt_protocol": SYNTHESIS_PROTOCOL, "prompt_sha256": protocol_hash(SYNTHESIS_PROTOCOL), "max_new_tokens": 64, "do_sample": False, "output": "final answer only", "chain_of_thought": False},
            "agent_loop": False,
            "repeated_retrieval": False,
        },
        "run_order": ["freeze both arms", "Arm A generation", "Arm A raw lock", "Arm B page evidence", "Arm B synthesis", "Arm B raw lock", "frozen evaluator"],
        "evaluator": {"requested_model": "gpt-4o-2024-08-06", "prompt_sha256": EVALUATOR_PROMPT_SHA, "prompt_file_sha256": sha256_file(EXTRACTION_PROMPT), "temperature": 0.0, "max_tokens": 256, "top_p": 1, "frequency_penalty": 0, "presence_penalty": 0, "maximum_attempts": 5, "scorer_sha256": sha256_file(ANSWER_EVAL), "manual_score_replacement": False},
        "statistics": {"draws": 10000, "paired_seed": 20260829, "document_cluster_seed": 20260830, "mcnemar": "exact two-sided", "subgroup_significance_tests": False},
        "decision_gates": {
            "strong_signal": {"delta_acc_gt": 0, "delta_f1_gt": 0, "at_least_one_paired_ci_fully_gt_zero": True, "f1_gain_percentage_points_gte": 3.0},
            "both": "BOTH_INTERVENTIONS_SHOW_SIGNAL",
            "neither_positive": "NO_INTERVENTION_JUSTIFIED",
            "positive_but_not_strong": "WEAK_OR_MIXED_SIGNAL",
            "ranking_if_both": ["F1 gain", "ACC gain", "latency/call cost"],
        },
        "failure_policy": {"checkpoint_each_logical_record": True, "completed_records_never_rerun": True, "persist_failure_and_stop": True, "oom": "stop; no model/pixel/ROI/evidence truncation rescue"},
        "prohibited": ["human annotation", "fabricated human labels", "OCR", "manual ROI", "gold answer localization", "answer-dependent localization", "training", "parameter sweep", "prompt tuning after score inspection", "agent loop", "repeated retrieval", "chain-of-thought request", "baseline rerun", "historical mutation", "deployment mutation", "paper mutation"],
    }
    prereg["scientific_config_sha256"] = canonical_sha({k: v for k, v in prereg.items() if k not in {"created_utc", "scientific_config_sha256"}})
    write_json(PREREG, prereg)
    return {"status": "PASS", "rollback": str(ROLLBACK), "aborted": str(ABORTED), "preregistered": str(PREREG), "scientific_config_sha256": prereg["scientific_config_sha256"]}

