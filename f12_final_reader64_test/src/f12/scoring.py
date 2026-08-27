from __future__ import annotations

import sys

from .config import B1_ROOT

B1_SOURCE = B1_ROOT / "src"
if str(B1_SOURCE) not in sys.path:
    sys.path.insert(0, str(B1_SOURCE))

from b1_m3docrag.answer_eval import score_answer  # noqa: E402


def aggregate(rows: list[dict]) -> dict:
    if not rows:
        return {"samples": 0, "acc": 0.0, "f1": 0.0, "precision": 0.0, "recall": 0.0}
    acc = sum(row["official_score"] for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row["api_extracted_answer"] != "Not answerable"]
    numerator = sum(row["official_score"] for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * recall * precision / (recall + precision) if recall + precision else 0.0
    return {"samples": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}

