from __future__ import annotations

import subprocess

from .config import (
    EXPECTED_CONDITION_COUNTS,
    EXPECTED_FILES,
    EXPECTED_TAGS,
    F13_CONDITIONS,
    HISTORICAL,
    POPULATION,
    R1_LOCK,
    WORKSPACE,
)
from .io_utils import read_json, read_jsonl, sha256_file


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_provenance() -> dict:
    tags: dict[str, dict] = {}
    for tag, expected in EXPECTED_TAGS.items():
        actual = git("rev-parse", f"refs/tags/{tag}^{{}}")
        tags[tag] = {"expected": expected, "actual": actual, "pass": actual == expected}
        if actual != expected:
            raise RuntimeError(f"Frozen tag mismatch: {tag}: {actual} != {expected}")

    files: dict[str, dict] = {}
    for path, expected in EXPECTED_FILES.items():
        actual = sha256_file(path)
        rel = path.relative_to(WORKSPACE).as_posix()
        files[rel] = {"expected": expected, "actual": actual, "pass": actual == expected}
        if actual != expected:
            raise RuntimeError(f"Frozen file mismatch: {rel}: {actual} != {expected}")

    dirty: dict[str, str] = {}
    for tag, directory in HISTORICAL.items():
        delta = git("diff", "--name-only", f"refs/tags/{tag}", "--", directory)
        dirty[tag] = delta
        if delta:
            raise RuntimeError(f"Historical directory drift from {tag}: {delta}")

    population = read_json(POPULATION)
    conditions = read_jsonl(F13_CONDITIONS)
    if len(population) != 150 or len({row["sample_id"] for row in population}) != 150:
        raise RuntimeError("Frozen population is not exactly 150 unique QA")
    if len({row["doc_id"] for row in population}) != 30:
        raise RuntimeError("Frozen population is not exactly 30 PDFs")
    if len(conditions) != 150 or len({row["sample_id"] for row in conditions}) != 150:
        raise RuntimeError("F1.3 conditions are not exactly 150 unique QA")
    counts = {state: sum(row["systems"]["C3"]["condition"] == state for row in conditions) for state in EXPECTED_CONDITION_COUNTS}
    if counts != EXPECTED_CONDITION_COUNTS:
        raise RuntimeError(f"F1.3 C3 condition count mismatch: {counts}")
    if [row["sample_id"] for row in population] != [row["sample_id"] for row in conditions]:
        raise RuntimeError("F1.3 condition order differs from final150")
    lock = read_json(R1_LOCK)
    if lock.get("canonical_sha256") != "2bbb626a09d72a6b73f764f17f3276c1dee2d561c0856ebda014f344f2e99f36":
        raise RuntimeError("R1 canonical lock hash mismatch")

    return {
        "status": "PASS",
        "tags": tags,
        "files": files,
        "historical_directories_clean_against_tags": True,
        "population": {"qa": 150, "pdfs": 30, "unique_sample_ids": 150},
        "c3_condition_counts": counts,
        "r1_canonical_lock_sha256": lock["canonical_sha256"],
    }
