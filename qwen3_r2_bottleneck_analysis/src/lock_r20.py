from __future__ import annotations

from datetime import datetime, timezone

from r2.config import OUTPUTS, R20_PROTOCOL, ROLLBACK, ROOT
from r2.io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_json


ARTIFACTS = (
    ROLLBACK,
    R20_PROTOCOL,
    OUTPUTS / "r2_0_provenance_verification.json",
    OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json",
    OUTPUTS / "r2_qwen3_c3_conditioned_samples.jsonl",
    OUTPUTS / "r2_old_to_qwen3_transitions.json",
)


def main() -> None:
    metrics = read_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json")
    samples = read_jsonl(OUTPUTS / "r2_qwen3_c3_conditioned_samples.jsonl")
    if metrics["join"] != {"key": "sample_id", "rows": 150, "unique": 150, "one_to_one": True, "fuzzy_matching": False}:
        raise RuntimeError("R2.0 join is not locked-ready")
    if len(samples) != 150 or len({row["sample_id"] for row in samples}) != 150:
        raise RuntimeError("R2.0 sample membership is incomplete")
    if not all(metrics[key] for key in ("no_inference", "no_gpt_call", "no_colpali_load")):
        raise RuntimeError("R2.0 zero-inference contract not satisfied")
    artifact_hashes = {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in ARTIFACTS}
    payload = {
        "schema_version": 1,
        "status": "R2_0_ANALYSIS_LOCKED_BEFORE_R2_1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC / ZERO-INFERENCE",
        "population": {"qa": 150, "pdfs": 30},
        "condition_counts": {state: metrics["by_condition"][state]["n"] for state in ("NONE", "PARTIAL", "COMPLETE")},
        "artifacts": artifact_hashes,
        "no_inference": True,
        "no_gpt_call": True,
        "no_colpali_load": True,
        "r1_modified": False,
        "deployment_modified": False,
    }
    payload["canonical_sha256"] = canonical_sha(payload)
    target = OUTPUTS / "R2_0_ANALYSIS_LOCK.json"
    write_json(target, payload)
    print({"status": payload["status"], "sha256": sha256_file(target), "canonical_sha256": payload["canonical_sha256"]})


if __name__ == "__main__":
    main()

