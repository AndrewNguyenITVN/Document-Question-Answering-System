from __future__ import annotations
import hashlib, subprocess
from .config import ANSWER_EVAL, C3_PAGES, C5_PAGES, CORRECTIONS, F11, F12, F13, F13_LOCK, POPULATION, PROTOCOL, RANKINGS, WORKSPACE, config
from .io_utils import read_json, sha256_file

def git(*args: str) -> str: return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()

def verify_frozen() -> dict:
    e = config()["frozen_inputs"]
    actual = {
        "f13_tag_commit": git("rev-list", "-n", "1", e["f13_tag"]), "f13_main_lock_sha256": sha256_file(F13_LOCK),
        "f12_tag_commit": git("rev-list", "-n", "1", e["f12_tag"]), "f12_main_lock_sha256": sha256_file(F12 / "outputs" / "F12_MAIN_FINAL_RESULTS_LOCK.json"),
        "f11_tag_commit": git("rev-list", "-n", "1", e["f11_tag"]), "protocol_sha256": sha256_file(PROTOCOL),
        "population_sha256": sha256_file(POPULATION), "correction_sha256": sha256_file(CORRECTIONS),
        "f11_full_ranking_sha256": sha256_file(RANKINGS), "f11_c3_pages_sha256": sha256_file(C3_PAGES),
        "f11_c5_pages_sha256": sha256_file(C5_PAGES), "frozen_answer_eval_source_sha256": sha256_file(ANSWER_EVAL),
    }
    for key, value in actual.items():
        if e.get(key) == "TO_BE_RECORDED_BEFORE_GENERATION": continue
        if value != e[key]: raise RuntimeError(f"Frozen mismatch {key}: expected {e[key]}, got {value}")
    for tag, root in ((e["f13_tag"], F13), (e["f12_tag"], F12), (e["f11_tag"], F11)):
        if git("diff", "--name-only", tag, "--", str(root.relative_to(WORKSPACE))): raise RuntimeError(f"Frozen project differs from {tag}")
    pop = read_json(POPULATION)
    if len(pop) != 150 or len({x["doc_id"] for x in pop}) != 30: raise RuntimeError("Population is not exact 150 QA / 30 PDFs")
    order_sha = hashlib.sha256("\n".join(x["sample_id"] for x in pop).encode()).hexdigest()
    return {**actual, "population_count": 150, "document_count": 30, "sample_order_sha256": order_sha, "all_checks_passed": True}

