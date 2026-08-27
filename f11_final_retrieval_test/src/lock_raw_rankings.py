from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from f11.config import OUTPUTS, POPULATION, PROTOCOL, RAW_ARTIFACTS, WORKSPACE
from f11.io_utils import read_json, read_jsonl, sha256_file, write_json
from f11.rankings import validate_full_row


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True, encoding="utf-8").strip()


def main() -> None:
    forbidden_results = [OUTPUTS / name for name in (
        "f11_retrieval_metrics.json", "f11_primary_s3_vs_c5.json", "f11_significance.json")]
    if any(path.exists() for path in forbidden_results):
        raise RuntimeError("Gold-scored metrics exist before raw-ranking lock")
    preflight = read_json(OUTPUTS / "f11_preflight_audit_check.json")
    if preflight["overall_result"] != "PASS" or preflight["retrieval_executed_before_check"]:
        raise RuntimeError("Preflight integrity check did not pass before retrieval")
    missing = [name for name in RAW_ARTIFACTS if not (OUTPUTS / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing raw artifacts: {missing}")
    for name in ("f11_bge_full_rankings.jsonl", "f11_colpali_full_rankings.jsonl",
                 "f11_equal_rrf_full_rankings.jsonl", "f11_p1_full_rankings.jsonl",
                 "f11_s3_full_rankings.jsonl"):
        rows = read_jsonl(OUTPUTS / name)
        if len(rows) != 150:
            raise RuntimeError(f"Incomplete {name}")
        for row in rows:
            validate_full_row(row)
            if set(row) & {"audited_gold_pages", "answer", "evidence_sources", "category_tags"}:
                raise RuntimeError(f"Gold leakage in {name}")
    payload = {
        "schema_version": 1,
        "status": "RAW_RANKINGS_LOCKED_BEFORE_GOLD_EVALUATION",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "preregistration_git_commit": git("rev-parse", "HEAD"),
        "population_sha256": sha256_file(POPULATION),
        "protocol_sha256": sha256_file(PROTOCOL),
        "raw_artifact_sha256": {name: sha256_file(OUTPUTS / name) for name in RAW_ARTIFACTS},
        "gold_fields_loaded_during_phase_a": False,
        "rankings_complete": True,
    }
    write_json(OUTPUTS / "F11_RAW_RANKINGS_LOCK.json", payload)
    print(json.dumps({"status": payload["status"], "artifacts": len(payload["raw_artifact_sha256"]),
                      "preregistration_commit": payload["preregistration_git_commit"]}, indent=2))


if __name__ == "__main__":
    main()
