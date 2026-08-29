from __future__ import annotations

import sys
from collections import Counter

from .config import (
    ANSWER_EVAL,
    CATEGORIES,
    CONDITIONS,
    EXPECTED_CONDITION_COUNTS,
    F13_CONDITIONS,
    OLD_C3_EXTRACTED,
    OUTPUTS,
    POPULATION,
    R1_EXTRACTED,
    R1_METRICS,
)
from .io_utils import read_json, read_jsonl, write_json, write_jsonl
from .provenance import verify_provenance


def aggregate(rows: list[dict], prediction_field: str = "qwen3_extracted_answer", score_field: str = "qwen3_official_score") -> dict:
    if not rows:
        return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(float(row[score_field]) for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row[prediction_field] != "Not answerable"]
    numerator = sum(float(row[score_field]) for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def _load_frozen_scorer():
    source_root = str(ANSWER_EVAL.parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from b1_m3docrag.answer_eval import score_answer
    return score_answer


def _unique(rows: list[dict], label: str) -> dict[str, dict]:
    result = {row["sample_id"]: row for row in rows}
    if len(result) != len(rows):
        raise RuntimeError(f"Duplicate sample_id in {label}")
    return result


def analyze_r20() -> dict:
    provenance = verify_provenance()
    population = read_json(POPULATION)
    r1_c3_rows = [row for row in read_jsonl(R1_EXTRACTED) if row["system"] == "C3"]
    old_rows = read_jsonl(OLD_C3_EXTRACTED)
    condition_rows = read_jsonl(F13_CONDITIONS)
    if not (len(population) == len(r1_c3_rows) == len(old_rows) == len(condition_rows) == 150):
        raise RuntimeError("R2.0 source row count mismatch")

    r1_by_id = _unique(r1_c3_rows, "R1 Qwen3 C3")
    old_by_id = _unique(old_rows, "old 3B C3")
    cond_by_id = _unique(condition_rows, "F1.3 conditions")
    pop_by_id = _unique(population, "final150")
    ids = [row["sample_id"] for row in population]
    expected = set(ids)
    for label, mapping in (("R1", r1_by_id), ("old", old_by_id), ("F1.3", cond_by_id)):
        if set(mapping) != expected:
            raise RuntimeError(f"Exact sample_id join mismatch for {label}")

    score_answer = _load_frozen_scorer()
    joined: list[dict] = []
    for sample_id in ids:
        meta = pop_by_id[sample_id]
        new = r1_by_id[sample_id]
        old = old_by_id[sample_id]
        condition_source = cond_by_id[sample_id]
        if len({meta["doc_id"], new["doc_id"], old["doc_id"], condition_source["doc_id"]}) != 1:
            raise RuntimeError(f"doc_id mismatch at {sample_id}")
        if new["question"] != meta["question"] or old["question"] != meta["question"]:
            raise RuntimeError(f"Question mismatch at {sample_id}")
        old_score = float(score_answer(meta["answer"], old["api_extracted_answer"], meta["answer_format"]))
        new_score = float(new["official_score"])
        condition = condition_source["systems"]["C3"]["condition"]
        old_correct, new_correct = old_score > 0, new_score > 0
        transition = (
            "rescue" if not old_correct and new_correct else
            "regression" if old_correct and not new_correct else
            "both_correct" if old_correct and new_correct else
            "both_wrong"
        )
        joined.append({
            "sample_id": sample_id,
            "doc_id": meta["doc_id"],
            "condition": condition,
            "audited_gold_pages": condition_source["audited_gold_pages"],
            "c3_retrieved_pages": condition_source["systems"]["C3"]["retrieved_pages"],
            "gold_intersection": condition_source["systems"]["C3"]["gold_intersection"],
            "category_tags": meta["category_tags"],
            "gold_answer": meta["answer"],
            "answer_format": meta["answer_format"],
            "old_3b_extracted_answer": old["api_extracted_answer"],
            "old_3b_official_score": old_score,
            "old_3b_correct": old_correct,
            "qwen3_extracted_answer": new["api_extracted_answer"],
            "qwen3_official_score": new_score,
            "qwen3_correct": new_correct,
            "transition": transition,
        })

    counts = Counter(row["condition"] for row in joined)
    if dict(counts) != EXPECTED_CONDITION_COUNTS:
        raise RuntimeError(f"Joined condition counts mismatch: {dict(counts)}")
    frozen_overall = read_json(R1_METRICS)["new_qwen3_8b"]["C3"]
    actual_overall = aggregate(joined)
    for metric in ("acc", "f1"):
        if abs(actual_overall[metric] - frozen_overall[metric]) > 1e-15:
            raise RuntimeError(f"Persisted R1 {metric} mismatch after join")

    by_condition: dict[str, dict] = {}
    for condition in CONDITIONS:
        subset = [row for row in joined if row["condition"] == condition]
        by_condition[condition] = {
            **aggregate(subset),
            "subgroups": {
                category: aggregate([row for row in subset if category in row["category_tags"]])
                for category in CATEGORIES
            },
        }

    wrong = [row for row in joined if row["qwen3_official_score"] == 0]
    wrong_counts = {condition: sum(row["condition"] == condition for row in wrong) for condition in CONDITIONS}
    wrong_decomposition = {
        "definition": "qwen3_official_score == 0",
        "total_wrong": len(wrong),
        "total_population": len(joined),
        "wrong_percentage_of_population": len(wrong) / len(joined),
        "by_condition": {
            condition: {
                "count": wrong_counts[condition],
                "percentage_of_wrong": wrong_counts[condition] / len(wrong) if wrong else 0.0,
                "percentage_of_condition": wrong_counts[condition] / EXPECTED_CONDITION_COUNTS[condition],
            }
            for condition in CONDITIONS
        },
    }

    transition_names = ("rescue", "regression", "both_correct", "both_wrong")
    transitions = {
        "definitions": {
            "wrong": "official_score == 0",
            "correct": "official_score > 0",
            "rescue": "old 3B wrong -> Qwen3 correct",
            "regression": "old 3B correct -> Qwen3 wrong",
        },
        "overall": {name: sum(row["transition"] == name for row in joined) for name in transition_names},
        "by_condition": {
            condition: {
                "n": EXPECTED_CONDITION_COUNTS[condition],
                **{name: sum(row["condition"] == condition and row["transition"] == name for row in joined) for name in transition_names},
            }
            for condition in CONDITIONS
        },
    }

    metrics = {
        "schema_version": 1,
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC / ZERO-INFERENCE",
        "source_system": "Qwen3-VL-8B NF4 C3 persisted R1 official scores",
        "join": {"key": "sample_id", "rows": 150, "unique": 150, "one_to_one": True, "fuzzy_matching": False},
        "overall": actual_overall,
        "by_condition": by_condition,
        "wrong_answer_decomposition": wrong_decomposition,
        "no_inference": True,
        "no_gpt_call": True,
        "no_colpali_load": True,
    }
    write_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json", metrics)
    write_jsonl(OUTPUTS / "r2_qwen3_c3_conditioned_samples.jsonl", joined)
    write_json(OUTPUTS / "r2_old_to_qwen3_transitions.json", transitions)
    write_json(OUTPUTS / "r2_0_provenance_verification.json", provenance)
    return {"metrics": metrics, "transitions": transitions, "provenance": provenance}
