from __future__ import annotations

import subprocess

from .config import ANSWER_EVAL_SOURCE, CORRECTIONS, F11_ROOT, F12_LOCK, F12_ROOT, POPULATION, PROTOCOL, SYSTEMS, WORKSPACE, config, f11_pages
from .io_utils import read_json, sha256_file


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_frozen() -> dict:
    cfg = config()
    expected = cfg["frozen_inputs"]
    lock = read_json(F12_LOCK)
    actual = {
        "f12_tag_commit": git("rev-list", "-n", "1", expected["f12_tag"]),
        "f12_main_lock_sha256": sha256_file(F12_LOCK),
        "f12_canonical_lock_sha256": lock["lock_canonical_sha256"],
        "protocol_sha256": sha256_file(PROTOCOL),
        "population_sha256": sha256_file(POPULATION),
        "correction_sha256": sha256_file(CORRECTIONS),
        "frozen_answer_eval_source_sha256": sha256_file(ANSWER_EVAL_SOURCE),
    }
    for system in SYSTEMS:
        actual[f"f11_{system.lower()}_pages_sha256"] = sha256_file(f11_pages(system))
    for key, value in actual.items():
        if value != expected[key]:
            raise RuntimeError(f"Frozen mismatch {key}: expected {expected[key]}, got {value}")
    for relative, digest in lock["artifact_sha256"].items():
        path = F12_ROOT / relative
        if not path.is_file() or sha256_file(path) != digest:
            raise RuntimeError(f"Frozen F1.2 artifact mismatch: {relative}")
    if git("diff", "--name-only", expected["f12_tag"], "--", str(F12_ROOT.relative_to(WORKSPACE))):
        raise RuntimeError("F1.2 project differs from frozen tag")
    if git("diff", "--name-only", "f11-final-retrieval-v1", "--", str(F11_ROOT.relative_to(WORKSPACE))):
        raise RuntimeError("F1.1 project differs from frozen tag")
    population = read_json(POPULATION)
    if len(population) != 150 or len({row["doc_id"] for row in population}) != 30:
        raise RuntimeError("Frozen final population size mismatch")
    correction_records = {row["sample_id"]: row for row in read_json(CORRECTIONS)["records"] if row.get("included_final")}
    for row in population:
        correction = correction_records.get(row["sample_id"])
        if correction is None or row["audited_evidence_pages"] != correction["audited_evidence_pages"]:
            raise RuntimeError(f"Population/correction mismatch: {row['sample_id']}")
    return {
        **actual,
        "f12_artifacts_verified": len(lock["artifact_sha256"]),
        "population_count": 150,
        "document_count": 30,
        "sample_order_sha256": __import__("hashlib").sha256("\n".join(row["sample_id"] for row in population).encode()).hexdigest(),
        "all_checks_passed": True,
    }

