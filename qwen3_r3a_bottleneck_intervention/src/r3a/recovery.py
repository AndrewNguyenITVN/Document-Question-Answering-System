from __future__ import annotations

from datetime import datetime, timezone

from .config import OUTPUTS, REASONING_EVIDENCE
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

