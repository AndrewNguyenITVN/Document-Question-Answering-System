from __future__ import annotations

import subprocess
from pathlib import Path

from .config import (
    ANSWER_SCORER,
    BRANCH,
    C5_INPUTS,
    C5_INPUT_SHA,
    C5_RANKINGS,
    EVALUATOR_PROMPT_SHA,
    EXTRACTION_PROMPT,
    POPULATION,
    PROJECT,
    R1_EVALUATED,
    R1_METRICS,
    R1_RAW,
    R3C_FAILURE_COMMIT,
    R4,
    ROOT,
    SCORER_SHA,
    STARTING_HEAD,
    TAGS,
)
from .io_utils import now_utc, read_json, read_jsonl, sha256_file


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_provenance(require_starting_head: bool = True) -> dict:
    checks: dict[str, dict] = {}
    for name, (tag, expected) in TAGS.items():
        actual = git("rev-list", "-n", "1", tag)
        checks[name] = {"tag": tag, "expected": expected, "actual": actual, "pass": actual == expected}
    r3c_lock = read_json(ROOT / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")
    checks["R3C"] = {
        "expected_commit": R3C_FAILURE_COMMIT,
        "status": r3c_lock["status"],
        "decision": r3c_lock["decision"],
        "final150_generation_calls": r3c_lock["final150_generation_calls"],
        "evaluator_calls": r3c_lock["evaluator_calls"],
        "pass": r3c_lock["status"] == "FAIL_CLOSED_BEFORE_FINAL150" and r3c_lock["final150_generation_calls"] == 0 and r3c_lock["evaluator_calls"] == 0,
    }
    r4_acceptance = read_json(R4 / "outputs" / "r4_technical_acceptance.json")
    direct_gate = read_json(R4 / "outputs" / "r4_direct_c5_technical_gate.json")
    checks["R4.0"] = {
        "technical_commit": STARTING_HEAD,
        "decision": r4_acceptance["decision"],
        "direct_c5_technical_pass": direct_gate["pass"],
        "direct_c5_complete": direct_gate["complete"],
        "pass": r4_acceptance["decision"] == "R4_TECH_GATE_FAIL_FORMAT" and direct_gate["pass"] and direct_gate["complete"] == 20,
    }
    checks["frozen_evaluator"] = {
        "prompt_sha256": sha256_file(EXTRACTION_PROMPT),
        "scorer_sha256": sha256_file(ANSWER_SCORER),
        "pass": sha256_file(EXTRACTION_PROMPT) == EVALUATOR_PROMPT_SHA and sha256_file(ANSWER_SCORER) == SCORER_SHA,
    }
    checks["R1_baseline"] = {
        "raw_sha256": sha256_file(R1_RAW),
        "evaluated_sha256": sha256_file(R1_EVALUATED),
        "metrics_sha256": sha256_file(R1_METRICS),
        "pass": True,
    }
    if git("branch", "--show-current") != BRANCH:
        raise RuntimeError("wrong R4.1A branch")
    if require_starting_head and git("rev-parse", "HEAD") != STARTING_HEAD:
        raise RuntimeError("R4.1A starting HEAD mismatch")
    if not all(item["pass"] for item in checks.values()):
        raise RuntimeError(f"provenance check failed: {checks}")
    return {"schema_version": 1, "created_utc": now_utc(), "branch": BRANCH, "starting_head": STARTING_HEAD, "checks": checks, "pass": True}


def verify_c5() -> dict:
    if sha256_file(C5_INPUTS) != C5_INPUT_SHA:
        raise RuntimeError("C5 input artifact SHA mismatch")
    c5 = read_jsonl(C5_INPUTS)
    rankings = read_jsonl(C5_RANKINGS)
    population = read_json(POPULATION)
    if len(c5) != 150 or len({row["sample_id"] for row in c5}) != 150:
        raise RuntimeError("C5 population incomplete or duplicated")
    if [row["sample_id"] for row in c5] != [row["sample_id"] for row in population]:
        raise RuntimeError("C5/final150 population order mismatch")
    ranking_by_id = {row["sample_id"]: row for row in rankings}
    unique_images: set[str] = set()
    verified_slots = 0
    for row in c5:
        if len(row["ordered_pages"]) != 5 or len(row["ordered_png_paths"]) != 5 or len(row["page_image_sha256"]) != 5:
            raise RuntimeError(f"C5 row is not exactly five pages: {row['sample_id']}")
        if ranking_by_id[row["sample_id"]]["selected_pages"] != row["ordered_pages"]:
            raise RuntimeError(f"C5 ranking/order mismatch: {row['sample_id']}")
        if not row.get("doc_id"):
            raise RuntimeError(f"missing document ID: {row['sample_id']}")
        for path_text, expected_sha in zip(row["ordered_png_paths"], row["page_image_sha256"]):
            path = Path(path_text)
            if not path.is_file() or sha256_file(path) != expected_sha:
                raise RuntimeError(f"C5 image/hash mismatch: {path}")
            unique_images.add(expected_sha)
            verified_slots += 1
    if len(unique_images) != 468 or verified_slots != 750:
        raise RuntimeError("C5 unique/logical image count mismatch")
    return {
        "schema_version": 1,
        "created_utc": now_utc(),
        "artifact": str(C5_INPUTS.relative_to(ROOT)),
        "artifact_sha256": sha256_file(C5_INPUTS),
        "supporting_ranking": str(C5_RANKINGS.relative_to(ROOT)),
        "supporting_ranking_sha256": sha256_file(C5_RANKINGS),
        "rows": len(c5),
        "unique_samples": len({row["sample_id"] for row in c5}),
        "logical_page_slots": verified_slots,
        "unique_page_images": len(unique_images),
        "exact_five_pages_and_order": True,
        "population_alignment": True,
        "all_png_hashes_valid": True,
        "retrieval_rerun": False,
        "embedding_recomputation": False,
        "pass": True,
    }

