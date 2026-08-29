from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from r2.config import EXPECTED_CONDITION_COUNTS, OUTPUTS  # noqa: E402
from r2.io_utils import read_json, read_jsonl, sha256_file  # noqa: E402
from r2.provenance import verify_provenance  # noqa: E402


def test_provenance_passes() -> None:
    result = verify_provenance()
    assert result["status"] == "PASS"
    assert result["population"] == {"qa": 150, "pdfs": 30, "unique_sample_ids": 150}
    assert result["c3_condition_counts"] == EXPECTED_CONDITION_COUNTS


def test_r20_exact_join_and_frozen_overall() -> None:
    metrics = read_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json")
    samples = read_jsonl(OUTPUTS / "r2_qwen3_c3_conditioned_samples.jsonl")
    assert len(samples) == len({row["sample_id"] for row in samples}) == 150
    assert metrics["join"]["one_to_one"] is True
    assert metrics["join"]["fuzzy_matching"] is False
    assert {state: metrics["by_condition"][state]["n"] for state in EXPECTED_CONDITION_COUNTS} == EXPECTED_CONDITION_COUNTS
    assert metrics["overall"]["acc"] == 0.3032918747228023
    assert metrics["overall"]["f1"] == 0.37289984597065856
    assert metrics["no_inference"] and metrics["no_gpt_call"] and metrics["no_colpali_load"]


def test_wrong_decomposition_and_transitions_are_exhaustive() -> None:
    metrics = read_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json")
    transitions = read_json(OUTPUTS / "r2_old_to_qwen3_transitions.json")
    wrong = metrics["wrong_answer_decomposition"]
    assert sum(item["count"] for item in wrong["by_condition"].values()) == wrong["total_wrong"]
    assert sum(transitions["overall"].values()) == 150
    for condition, expected in EXPECTED_CONDITION_COUNTS.items():
        row = transitions["by_condition"][condition]
        assert sum(row[key] for key in ("rescue", "regression", "both_correct", "both_wrong")) == expected


def test_r20_lock_hashes() -> None:
    lock_path = OUTPUTS / "R2_0_ANALYSIS_LOCK.json"
    if not lock_path.is_file():
        return
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    assert lock["status"] == "R2_0_ANALYSIS_LOCKED_BEFORE_R2_1"
    for relative, expected in lock["artifacts"].items():
        assert sha256_file(ROOT / relative) == expected

