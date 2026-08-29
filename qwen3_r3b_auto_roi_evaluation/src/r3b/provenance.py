from .config import *
from .io_utils import git, now, read_json, read_jsonl, sha256_file, write_json

def verify() -> dict:
    checks = {}
    checks["r1_tag_target"] = git("rev-list", "-n", "1", R1_TAG) == R1_TARGET
    checks["r2_tag_target"] = git("rev-list", "-n", "1", R2_TAG) == R2_TARGET
    checks["r2_lock_sha256"] = sha256_file(R2_LOCK) == R2_LOCK_SHA
    checks["population_sha256"] = sha256_file(POPULATION) == POPULATION_SHA
    checks["arm_a_raw_sha256"] = sha256_file(ARM_A_RAW) == ARM_A_RAW_SHA
    checks["arm_a_raw_lock_sha256"] = sha256_file(ARM_A_RAW_LOCK) == ARM_A_RAW_LOCK_SHA
    acceptance = read_json(R3A_ACCEPTANCE)
    checks["r3a_fail_closed"] = acceptance.get("status") == "FAIL_CLOSED"
    checks["r3a_evaluator_never_run"] = acceptance.get("evaluator_calls") == 0
    checks["r3a_no_main_result"] = not (R3A_ROOT / "outputs" / "R3A_MAIN_RESULTS_LOCK.json").exists()
    raw, pop, baseline = read_jsonl(ARM_A_RAW), read_json(POPULATION), read_jsonl(R2_BASELINE)
    ids = [r["sample_id"] for r in raw]
    checks["arm_a_150_rows"] = len(raw) == 150
    checks["arm_a_150_unique"] = len(set(ids)) == 150
    checks["arm_a_all_complete"] = all(r.get("status") == "completed" and r.get("error") is None for r in raw)
    checks["exact_population_order"] = ids == [r["sample_id"] for r in pop]
    checks["exact_baseline_order"] = ids == [r["sample_id"] for r in baseline]
    checks["raw_lock_points_to_raw"] = read_json(ARM_A_RAW_LOCK).get("raw_sha256") == ARM_A_RAW_SHA
    if not all(checks.values()):
        raise RuntimeError(f"R3B-A provenance fail-closed: {[k for k,v in checks.items() if not v]}")
    result = {
        "schema_version": 1, "verified_utc": now(), "status": "PASS", "checks": checks,
        "r3a_status": "FAIL-CLOSED / INCOMPLETE", "r3a_cross_arm_decision": None,
        "statement": "R3B-A does not retroactively complete R3A.",
    }
    write_json(PROVENANCE, result)
    return result

def prepare() -> None:
    verify()
    rollback = {
        "schema_version": 1, "created_utc": now(),
        "r1": {"tag": R1_TAG, "target": R1_TARGET, "safe_system": "ColPali C3 -> Qwen3-VL-8B NF4"},
        "r2": {"tag": R2_TAG, "target": R2_TARGET, "main_lock_sha256": R2_LOCK_SHA},
        "r3a_preregistration_commit": R3A_PREREG_COMMIT,
        "r3a_arm_a_raw_sha256": ARM_A_RAW_SHA, "r3a_arm_a_raw_lock_sha256": ARM_A_RAW_LOCK_SHA,
        "r3a_failure_status_commit": START_COMMIT, "current_starting_head": START_COMMIT,
        "rollback_instruction": "Delete only qwen3_r3b_auto_roi_evaluation and return to the recorded R3A failure commit; never modify R1/R2/R3A.",
    }
    prereg = {
        "schema_version": 1, "created_utc": now(),
        "scientific_status": "SUPPLEMENTARY / POST-FAILURE / SALVAGE ANALYSIS OF A PRE-EXISTING LOCKED ARM",
        "arm_a": {"raw_sha256": ARM_A_RAW_SHA, "raw_lock_sha256": ARM_A_RAW_LOCK_SHA, "n": 150, "method": "exact audited R2 gold pages + maximum 2 frozen automatic 288-DPI ROI; full gold pages retained"},
        "baseline": {"identity": "Frozen R2 Qwen3 gold-page Oracle", "tag": R2_TAG, "target": R2_TARGET, "main_lock_sha256": R2_LOCK_SHA, "rerun": False},
        "population": {"identity": "exact final150", "sha256": POPULATION_SHA, "pairing": "sample_id in exact persisted order", "n": 150},
        "evaluator": {"requested_model": "gpt-4o-2024-08-06", "prompt_sha256": PROMPT_SHA, "scorer_sha256": SCORER_SHA, "temperature": 0.0, "max_tokens": 256, "top_p": 1, "frequency_penalty": 0, "presence_penalty": 0, "maximum_attempts": 5, "manual_scoring": False},
        "metrics": ["ACC", "F1", "precision", "recall", "delta_ACC", "delta_F1"],
        "statistics": {"paired_bootstrap": {"draws": 10000, "seed": 20260825}, "document_cluster_bootstrap": {"draws": 10000, "seed": 20260826, "cluster": "doc_id"}, "mcnemar": "exact two-sided on score>0 binary correctness"},
        "subgroups": {"categories": list(CATEGORIES), "descriptive_only": True, "significance_tests": False, "overlap": True},
        "transitions": {"oracle95": "baseline official_score == 0", "binary_correct": "official_score > 0", "all150": True},
        "decision_gate": {
            "AUTO_ROI_SIGNAL_SUPPORTED": "delta_ACC >= 0 AND delta_F1 >= 0.03 AND rescues > regressions AND at least one paired ACC/F1 CI fully above 0",
            "AUTO_ROI_WEAK_SIGNAL": "delta_ACC >= 0 AND delta_F1 > 0, unless strong",
            "AUTO_ROI_MIXED_TRADEOFF": "exactly one of delta_ACC and delta_F1 improves while the other decreases",
            "AUTO_ROI_NOT_SUPPORTED": "delta_ACC <= 0 AND delta_F1 <= 0, or otherwise clearly fails the frozen quality gate",
        },
        "interpretation_limits": ["Gold pages + AUTO ROI only", "Do not claim production C3+ROI validation", "Do not tune after scores"],
        "forbidden_execution": ["Qwen generation", "ColPali", "PDF rendering", "ROI generation/ranking", "Arm B", "reasoning experiment", "production C3+ROI"],
    }
    write_json(ROLLBACK, rollback)
    write_json(PREREG, prereg)
