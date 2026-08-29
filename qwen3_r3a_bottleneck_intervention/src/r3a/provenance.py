from __future__ import annotations

import subprocess
from collections import Counter

from .config import POPULATION, R2_COMMIT, R2_EXTRACTED, R2_LOCK, R2_LOCK_SHA, R2_MANIFEST, R2_METRICS, R2_TAG, WORKSPACE
from .io_utils import read_json, read_jsonl, sha256_file


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_r2() -> dict:
    tag_target = git("rev-parse", f"refs/tags/{R2_TAG}^{{}}")
    if tag_target != R2_COMMIT:
        raise RuntimeError(f"R2 tag mismatch: {tag_target}")
    lock_sha = sha256_file(R2_LOCK)
    if lock_sha != R2_LOCK_SHA:
        raise RuntimeError(f"R2 main lock mismatch: {lock_sha}")
    population = read_json(POPULATION)
    manifest = read_jsonl(R2_MANIFEST)
    baseline = read_jsonl(R2_EXTRACTED)
    metrics = read_json(R2_METRICS)
    ids = [row["sample_id"] for row in population]
    if len(population) != 150 or len(set(ids)) != 150 or len({row["doc_id"] for row in population}) != 30:
        raise RuntimeError("Frozen final150 population mismatch")
    if ids != [row["sample_id"] for row in manifest] or ids != [row["sample_id"] for row in baseline]:
        raise RuntimeError("R2 manifest/baseline order mismatch")
    histogram = dict(sorted(Counter(row["gold_page_count"] for row in manifest).items()))
    if histogram != {1: 88, 2: 38, 3: 12, 4: 4, 5: 4, 6: 4}:
        raise RuntimeError(f"R2 page histogram mismatch: {histogram}")
    oracle = metrics["qwen3_gold_page_oracle"]
    if round(oracle["acc"] * 100, 2) != 35.96 or round(oracle["f1"] * 100, 2) != 39.95:
        raise RuntimeError("R2 Oracle metrics mismatch")
    if sum(row["official_score"] == 0 for row in baseline) != 95:
        raise RuntimeError("R2 Oracle zero-failure count mismatch")
    return {
        "status": "PASS",
        "tag": R2_TAG,
        "tag_target": tag_target,
        "main_lock_sha256": lock_sha,
        "qa": 150,
        "pdfs": 30,
        "page_count_histogram": histogram,
        "oracle_acc": oracle["acc"],
        "oracle_f1": oracle["f1"],
        "oracle_score_zero": 95,
    }

