from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r41a.analysis import aggregate, mcnemar


def _row(sample_id, score, gold="x", prediction="x"):
    return {
        "sample_id": sample_id,
        "doc_id": "d",
        "official_score": score,
        "gold_answer": gold,
        "api_extracted_answer": prediction,
    }


def test_aggregate_matches_frozen_semantics():
    rows = [_row("a", 1.0), _row("b", 0.0), _row("c", 0.5)]
    result = aggregate(rows)
    assert result["acc"] == 0.5
    assert result["precision"] == 0.5
    assert result["recall"] == 0.5
    assert result["f1"] == 0.5


def test_mcnemar_transitions():
    reference = [_row("a", 0), _row("b", 1), _row("c", 1), _row("d", 0)]
    candidate = [_row("a", 1), _row("b", 0), _row("c", 1), _row("d", 0)]
    result = mcnemar(reference, candidate)
    assert result["rescues"] == 1
    assert result["regressions"] == 1
    assert result["both_correct"] == 1
    assert result["both_wrong"] == 1
    assert result["exact_two_sided_p"] == 1.0

