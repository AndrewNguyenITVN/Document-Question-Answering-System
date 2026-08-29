from __future__ import annotations

from datetime import datetime, timezone

from r2.config import OUTPUTS, R21_PREREGISTERED
from r2.generation import MANIFEST, RAW, RAW_LOCK, _verify_preflight
from r2.io_utils import read_jsonl, sha256_file, write_json
from r2.provenance import git


def main() -> None:
    if RAW_LOCK.exists():
        raise RuntimeError("Oracle raw lock already exists")
    prereg, _r1_cfg, manifest, prereg_commit = _verify_preflight()
    rows = read_jsonl(RAW)
    if len(rows) != 150 or len({row["sample_id"] for row in rows}) != 150:
        raise RuntimeError("Cannot lock incomplete/non-unique Oracle raw outputs")
    if [row["sample_id"] for row in rows] != [row["sample_id"] for row in manifest]:
        raise RuntimeError("Oracle raw order differs from manifest")
    for row, page in zip(rows, manifest):
        if row["status"] != "completed" or row.get("error") is not None or row.get("oom"):
            raise RuntimeError(f"Cannot lock failed Oracle row: {row['sample_id']}")
        if row["input_identity_sha256"] != page["input_identity_sha256"]:
            raise RuntimeError(f"Oracle raw input identity mismatch: {row['sample_id']}")
    lock = {
        "schema_version": 1,
        "status": "QWEN3_ORACLE_RAW_LOCKED_BEFORE_GOLD_EVALUATION",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "logical_predictions": 150,
        "unique_sample_ids": 150,
        "completed": 150,
        "failed": 0,
        "oom": 0,
        "raw_sha256": sha256_file(RAW),
        "manifest_sha256": sha256_file(MANIFEST),
        "preregistration_sha256": sha256_file(R21_PREREGISTERED),
        "preregistration_commit": prereg_commit,
        "model_revision": prereg["model"]["revision"],
        "reader_config_hash": prereg["model"]["r1_scientific_config_sha256"],
        "prompt_hash": prereg["prompt"]["semantic_prompt_sha256"],
        "gold_answers_loaded_during_generation": False,
        "evaluator_loaded_during_generation": False,
        "evaluator_calls_before_lock": 0,
        "git_commit_before_raw_lock": git("rev-parse", "HEAD"),
    }
    write_json(RAW_LOCK, lock)
    print({"status": lock["status"], "raw_sha256": lock["raw_sha256"], "lock_sha256": sha256_file(RAW_LOCK)})


if __name__ == "__main__":
    main()

