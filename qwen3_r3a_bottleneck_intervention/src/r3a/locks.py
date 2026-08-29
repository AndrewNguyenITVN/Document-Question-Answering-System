from __future__ import annotations

from datetime import datetime, timezone

from .config import ARM_B_AMENDMENT, PREREG, REASONING_EVIDENCE, REASONING_RAW, REASONING_RAW_LOCK, ROI_RAW, ROI_RAW_LOCK, SELECTED
from .io_utils import read_jsonl, sha256_file, write_json
from .provenance import git, verify_r2


def lock_arm(arm: str) -> dict:
    verify_r2()
    arm = arm.upper()
    if arm == "A":
        raw, lock, status = ROI_RAW, ROI_RAW_LOCK, "R3A_ROI_RAW_LOCKED_BEFORE_GOLD_EVALUATION"
        extra = {"selected_regions_sha256": sha256_file(SELECTED)}
    elif arm == "B":
        raw, lock, status = REASONING_RAW, REASONING_RAW_LOCK, "R3A_REASONING_RAW_LOCKED_BEFORE_GOLD_EVALUATION"
        extra = {"reasoning_evidence_sha256": sha256_file(REASONING_EVIDENCE), "reasoning_evidence_rows": len(read_jsonl(REASONING_EVIDENCE)), "arm_b_amendment_sha256": sha256_file(ARM_B_AMENDMENT)}
    else:
        raise ValueError(arm)
    if lock.exists():
        raise RuntimeError(f"Arm {arm} raw lock already exists")
    rows = read_jsonl(raw)
    if len(rows) != 150 or len({row["sample_id"] for row in rows}) != 150 or any(row["status"] != "completed" for row in rows):
        raise RuntimeError(f"Arm {arm} raw predictions incomplete")
    value = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "status": status, "arm": arm, "logical_predictions": 150, "raw_sha256": sha256_file(raw), "preregistration_sha256": sha256_file(PREREG), "git_commit_before_lock": git("rev-parse", "HEAD"), "gold_or_evaluator_loaded_during_generation": False, **extra}
    write_json(lock, value)
    return value
