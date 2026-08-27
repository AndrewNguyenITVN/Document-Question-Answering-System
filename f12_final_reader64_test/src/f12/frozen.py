from __future__ import annotations

import subprocess

from .config import (
    ANSWER_EVAL_SOURCE,
    CORRECTIONS,
    EXTRACTION_PROMPT,
    F11_MANIFEST,
    POPULATION,
    PREREGISTERED,
    PROTOCOL,
    SYSTEMS,
    WORKSPACE,
    config,
    f11_pages,
)
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file
from .prompt_protocol import prompt_hash


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_frozen() -> dict:
    cfg = config()
    expected = cfg["frozen_inputs"]
    actual = {
        "protocol_sha256": sha256_file(PROTOCOL),
        "population_sha256": sha256_file(POPULATION),
        "correction_sha256": sha256_file(CORRECTIONS),
        "f11_tag_commit": git("rev-list", "-n", "1", "f11-final-retrieval-v1"),
        "frozen_answer_eval_source_sha256": sha256_file(ANSWER_EVAL_SOURCE),
    }
    manifest = read_json(F11_MANIFEST)
    for system in SYSTEMS:
        key = f"f11_{system.lower()}_pages_sha256"
        path = f11_pages(system)
        actual[key] = sha256_file(path)
        manifest_key = f"outputs/{path.name}"
        if manifest["artifact_sha256"].get(manifest_key) != actual[key]:
            raise RuntimeError(f"F1.1 manifest mismatch for {system}")
    for key, value in actual.items():
        if value != expected[key]:
            raise RuntimeError(f"Frozen mismatch {key}: expected {expected[key]}, got {value}")
    protocol = read_json(PROTOCOL)
    for key, value in cfg["reader"].items():
        if protocol["reader"].get(key) != value:
            raise RuntimeError(f"Reader config differs from final protocol: {key}")
    if protocol["reader"].get("page_order_rule") != "exact retrieval-policy order; never sort by page_idx before reader inference":
        raise RuntimeError("Final reader page-order rule mismatch")
    for key, value in cfg["evaluator"].items():
        if key != "maximum_attempts" and protocol["evaluator"].get(key) != value:
            raise RuntimeError(f"Evaluator config differs from final protocol: {key}")
    reader_basis = {key: value for key, value in cfg["reader"].items() if key != "reader_config_sha256"}
    if canonical_sha(reader_basis) != cfg["reader"]["reader_config_sha256"]:
        raise RuntimeError("Reader config canonical hash mismatch")
    if prompt_hash() != cfg["reader"]["reader_prompt_sha256"]:
        raise RuntimeError("Reader prompt hash mismatch")
    if sha256_file(EXTRACTION_PROMPT) != cfg["evaluator"]["prompt_sha256"]:
        raise RuntimeError("Evaluator prompt hash mismatch")
    population = read_json(POPULATION)
    expected_ids = [row["sample_id"] for row in population]
    if len(population) != 150 or len({row["doc_id"] for row in population}) != 30:
        raise RuntimeError("Final population size mismatch")
    for system in SYSTEMS:
        if [row["sample_id"] for row in read_jsonl(f11_pages(system))] != expected_ids:
            raise RuntimeError(f"F1.1 {system} order mismatch")
    if git("diff", "--name-only", "f11-final-retrieval-v1", "--", "f11_final_retrieval_test"):
        raise RuntimeError("Frozen F1.1 project differs from tag")
    return {**actual, "population_count": 150, "document_count": 30, "all_checks_passed": True}
