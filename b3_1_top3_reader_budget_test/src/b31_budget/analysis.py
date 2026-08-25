from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

from .config import B1_ROOT, PROMPT_SHA256
from .io_utils import read_jsonl, write_json


B1_SRC = B1_ROOT / "src"
if str(B1_SRC) not in sys.path:
    sys.path.insert(0, str(B1_SRC))

from b1_m3docrag.answer_eval import evaluate_answers  # noqa: E402


CATEGORIES = ("overall", "single_page", "cross_page", "text_layout", "table", "chart_figure")


def in_category(row: dict, category: str) -> bool:
    pages = row["audited_gold_pages"]
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if category == "overall":
        return True
    if category == "single_page":
        return len(pages) == 1
    if category == "cross_page":
        return len(pages) > 1
    if category == "text_layout":
        return "text" in sources or "layout" in sources
    if category == "table":
        return "table" in sources
    if category == "chart_figure":
        return "chart" in sources or "figure" in sources
    raise KeyError(category)


def compact(value: dict) -> dict:
    return {key: value[key] for key in ("samples", "acc", "f1", "precision", "recall")}


def validate_extraction(rows: list[dict]) -> None:
    if len(rows) != 37:
        raise ValueError(f"Expected 37 rows, found {len(rows)}")
    if any(not row.get("api_extracted_answer") or row.get("api_extraction_error") for row in rows):
        raise ValueError("GPT-4o extraction is incomplete")
    if {row["api_extraction_requested_model"] for row in rows} != {"gpt-4o-2024-08-06"}:
        raise ValueError("Evaluator snapshot mismatch")
    if {row["api_extraction_prompt_sha256"] for row in rows} != {PROMPT_SHA256}:
        raise ValueError("Extraction prompt SHA mismatch")
    configs = {json.dumps(row["api_extraction_config"], sort_keys=True) for row in rows}
    if len(configs) != 1:
        raise ValueError("Extraction configuration is not uniform")


def enrich(rows: list[dict], population: list[dict]) -> list[dict]:
    by_id = {row["sample_id"]: row for row in rows}
    result = []
    for gold in population:
        row = dict(by_id[gold["sample_id"]])
        for field in ("raw_gold_pages", "audited_gold_pages", "gold_answer", "answer_format", "evidence_sources"):
            row[field] = gold[field]
        result.append(row)
    return result


def category_metrics(rows: list[dict]) -> dict:
    formats = {row["sample_id"]: row["answer_format"] for row in rows}
    return {
        category: compact(evaluate_answers([row for row in rows if in_category(row, category)], formats, "api_extracted_answer"))
        for category in CATEGORIES
    }


def transition(score32: float, score64: float) -> str:
    if score32 == 0 and score64 > 0:
        return "rescue"
    if score32 > 0 and score64 < score32:
        return "regression"
    if score64 > score32:
        return "partial_improvement"
    if score64 < score32:
        return "partial_regression"
    return "unchanged"


def compare(reader32_path: Path, reader64_path: Path, population_path: Path, output_path: Path, transition_path: Path) -> dict:
    population = read_jsonl(population_path)
    rows32 = enrich(read_jsonl(reader32_path), population)
    rows64 = enrich(read_jsonl(reader64_path), population)
    validate_extraction(rows32)
    validate_extraction(rows64)
    ids32 = [row["sample_id"] for row in rows32]
    ids64 = [row["sample_id"] for row in rows64]
    if ids32 != ids64:
        raise ValueError("Reader32 and reader64 sample IDs differ")
    for left, right in zip(rows32, rows64):
        left_pages = [item["page_idx"] for item in left["retrieval_results"][:3]]
        right_pages = [item["page_idx"] for item in right["retrieval_results"][:3]]
        if left_pages != right_pages:
            raise ValueError(f"Top-3 mismatch for {left['sample_id']}")

    metrics32, metrics64 = category_metrics(rows32), category_metrics(rows64)
    formats = {row["sample_id"]: row["answer_format"] for row in rows32}
    score32 = {item["sample_id"]: item["score"] for item in evaluate_answers(rows32, formats, "api_extracted_answer")["per_sample"]}
    score64 = {item["sample_id"]: item["score"] for item in evaluate_answers(rows64, formats, "api_extracted_answer")["per_sample"]}
    details = []
    counts = {name: 0 for name in ("rescue", "regression", "partial_improvement", "partial_regression", "unchanged")}
    for left, right in zip(rows32, rows64):
        sid = left["sample_id"]
        kind = transition(score32[sid], score64[sid])
        counts[kind] += 1
        details.append({
            "sample_id": sid,
            "question": left["question"],
            "gold_answer": left["gold_answer"],
            "audited_gold_pages": left["audited_gold_pages"],
            "retrieved_top3": [item["page_idx"] for item in left["retrieval_results"][:3]],
            "evidence_sources": left["evidence_sources"],
            "reader32_raw": left["prediction"],
            "reader64_raw": right["prediction"],
            "reader32_extracted": left["api_extracted_answer"],
            "reader64_extracted": right["api_extracted_answer"],
            "reader32_score": score32[sid],
            "reader64_score": score64[sid],
            "transition": kind,
        })
    deltas = {
        category: {
            "reader64_minus_reader32_acc": metrics64[category]["acc"] - metrics32[category]["acc"],
            "reader64_minus_reader32_f1": metrics64[category]["f1"] - metrics32[category]["f1"],
        }
        for category in CATEGORIES
    }
    overall_delta = deltas["overall"]["reader64_minus_reader32_f1"]
    if overall_delta >= 0.02 and counts["rescue"] > counts["regression"]:
        decision = "READER64_IMPROVES_B1_TOP3"
    elif overall_delta <= -0.02 or counts["regression"] >= counts["rescue"] + 2:
        decision = "READER64_HURTS_B1_TOP3"
    else:
        decision = "READER64_NO_CLEAR_GAIN"
    result = {
        "milestone": "B3.1 controlled B1 top-3 reader token-budget ablation",
        "population": {"samples": 37, "sample_ids": ids32},
        "controlled_variable": "max_new_tokens: 32 vs 64",
        "fairness": {
            "same_sample_ids": True,
            "same_frozen_colpali_top3": True,
            "same_reader_model_nf4_visual_budget_prompt_decoding": True,
            "same_gpt4o_snapshot_prompt_and_config": True,
        },
        "metrics": {"reader32": metrics32, "reader64": metrics64},
        "deltas": deltas,
        "transitions": counts,
        "decision": decision,
        "decision_rule": "Improve when overall F1 delta >= +0.02 and rescues > regressions; hurt when F1 delta <= -0.02 or regressions >= rescues+2; otherwise no clear gain.",
        "reader64_resources": {
            "average_generation_ms": statistics.fmean(float(row.get("generation_ms", 0)) for row in rows64),
            "peak_vram_mb": max(float(row.get("peak_vram_mb", 0)) for row in rows64),
            "failures": sum(bool(row.get("error")) for row in rows64),
        },
        "evaluator": {
            "requested_model": "gpt-4o-2024-08-06",
            "prompt_sha256": PROMPT_SHA256,
            "config": rows64[0]["api_extraction_config"],
            "reader64_request_ids": [row["api_extraction_request_id"] for row in rows64],
        },
    }
    write_json(output_path, result)
    write_json(transition_path, {"counts": counts, "details": details})
    return result

