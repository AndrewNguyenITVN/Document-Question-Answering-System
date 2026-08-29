from __future__ import annotations

from datetime import datetime, timezone

from .config import ARM_B_AMENDMENT, ARM_B_AMENDMENT_1, OUTPUTS, REASONING_EVIDENCE, SUPERSEDED_REASONING_AMENDMENT_1, SUPERSEDED_REASONING_ATTEMPT
from .io_utils import read_json, sha256_file
from .io_utils import read_jsonl, write_jsonl


def recover_preinference_prompt_plumbing_failure() -> dict:
    rows = read_jsonl(REASONING_EVIDENCE)
    if len(rows) != 1:
        raise RuntimeError("Recovery applies only to the single reviewed pre-inference failure")
    row = rows[0]
    if row.get("status") != "failed" or row.get("raw_evidence_output") or "KeyError: '\"relevant\"'" not in row.get("error", ""):
        raise RuntimeError("Failure does not match the reviewed pre-inference JSON-brace plumbing defect")
    failure_log = OUTPUTS / "r3a_generation_failures.jsonl"
    archived = {**row, "reviewed_utc": datetime.now(timezone.utc).isoformat(), "disposition": "PREINFERENCE_PROMPT_INTERPOLATION_DEFECT_FIXED_WITHOUT_SEMANTIC_PROMPT_CHANGE", "qwen_call_executed": False}
    write_jsonl(failure_log, [archived])
    write_jsonl(REASONING_EVIDENCE, [])
    return {"status": "RECOVERED_AFTER_REVIEW", "archived_failures": 1, "qwen_calls_before_failure": 0, "semantic_prompt_changed": False}


def apply_arm_b_budget_amendment() -> dict:
    amendment = read_json(ARM_B_AMENDMENT_1)
    if amendment.get("status") != "USER_AUTHORIZED_POST_PREREGISTRATION_AMENDMENT" or amendment.get("amended_max_new_tokens") != 192:
        raise RuntimeError("Arm B amendment is invalid")
    rows = read_jsonl(REASONING_EVIDENCE)
    if len(rows) != 4 or [row.get("status") for row in rows] != ["completed", "completed", "completed", "failed"]:
        raise RuntimeError("Expected exact four-row pre-amendment attempt")
    failed = rows[-1]
    if "No JSON object" not in failed.get("error", "") or not failed.get("raw_evidence_output", "").startswith("{"):
        raise RuntimeError("Pre-amendment failure is not the reviewed truncated JSON case")
    archived = [{**row, "superseded_by_arm_b_amendment_sha256": sha256_file(ARM_B_AMENDMENT_1), "used_in_final_arm_b": False} for row in rows]
    write_jsonl(SUPERSEDED_REASONING_ATTEMPT, archived)
    write_jsonl(REASONING_EVIDENCE, [])
    return {"status": "AMENDMENT_APPLIED", "superseded_rows": 4, "completed_rows_superseded": 3, "failed_rows_superseded": 1, "semantic_prompt_changed": False, "new_max_new_tokens": 192}


def apply_final_arm_b_budget_amendment() -> dict:
    amendment = read_json(ARM_B_AMENDMENT)
    if amendment.get("status") != "USER_AUTHORIZED_FINAL_TECHNICAL_BUDGET_AMENDMENT" or amendment.get("amended_max_new_tokens") != 768:
        raise RuntimeError("Final Arm B amendment is invalid")
    if amendment.get("parent_amendment_sha256") != sha256_file(ARM_B_AMENDMENT_1):
        raise RuntimeError("Final Arm B amendment parent hash mismatch")
    rows = read_jsonl(REASONING_EVIDENCE)
    if len(rows) != 4 or [row.get("status") for row in rows] != ["completed", "completed", "completed", "failed"]:
        raise RuntimeError("Expected exact four-row Amendment 1 attempt")
    failed = rows[-1]
    if failed.get("max_new_tokens") != 192 or "No JSON object" not in failed.get("error", "") or not failed.get("raw_evidence_output", "").startswith("{"):
        raise RuntimeError("Amendment 1 failure is not the reviewed 192-token truncated JSON case")
    archived = [{**row, "superseded_by_arm_b_amendment_sha256": sha256_file(ARM_B_AMENDMENT), "used_in_final_arm_b": False} for row in rows]
    write_jsonl(SUPERSEDED_REASONING_AMENDMENT_1, archived)
    write_jsonl(REASONING_EVIDENCE, [])
    return {"status": "FINAL_AMENDMENT_APPLIED", "superseded_rows": 4, "completed_rows_superseded": 3, "failed_rows_superseded": 1, "semantic_prompt_changed": False, "new_max_new_tokens": 768, "further_budget_escalation_allowed": False}
