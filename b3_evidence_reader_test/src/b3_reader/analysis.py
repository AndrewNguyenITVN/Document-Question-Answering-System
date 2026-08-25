from __future__ import annotations

import ast
import json
import re
import statistics
from pathlib import Path

from .frozen_b1 import evaluate_answers
from .io_utils import read_jsonl, write_json


CATEGORIES = ("overall", "single_page", "cross_page", "text_layout", "table", "chart_figure")


def in_category(row: dict, category: str) -> bool:
    pages = row["audited_gold_pages"]
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if category == "overall": return True
    if category == "single_page": return len(pages) == 1
    if category == "cross_page": return len(pages) > 1
    if category == "text_layout": return "text" in sources or "layout" in sources
    if category == "table": return "table" in sources
    if category == "chart_figure": return "chart" in sources or "figure" in sources
    raise KeyError(category)


def compact(metrics: dict) -> dict:
    return {key: metrics[key] for key in ("samples", "acc", "f1", "precision", "recall")}


def classify_transition(direct_score: float, structured_score: float) -> str:
    if direct_score == 0 and structured_score > 0:
        return "rescue"
    if direct_score > 0 and structured_score < direct_score:
        return "regression"
    if structured_score > direct_score:
        return "partial_improvement"
    if 0 < structured_score < direct_score:
        return "partial_regression"
    return "unchanged"


def category_metrics(rows: list[dict], prediction_field: str = "api_extracted_answer") -> dict:
    formats = {row["sample_id"]: row["answer_format"] for row in rows}
    return {
        category: compact(evaluate_answers([r for r in rows if in_category(r, category)], formats, prediction_field))
        for category in CATEGORIES
    }


def write_population_metrics(input_path: Path, output_path: Path) -> dict:
    rows = read_jsonl(input_path)
    if len(rows) != 37 or any(not row.get("api_extracted_answer") or row.get("api_extraction_error") for row in rows):
        raise ValueError("Expected 37 complete GPT-4o-extracted rows")
    requested_models = sorted({row["api_extraction_requested_model"] for row in rows})
    prompt_hashes = sorted({row["api_extraction_prompt_sha256"] for row in rows})
    configs = {json.dumps(row["api_extraction_config"], sort_keys=True) for row in rows}
    if len(requested_models) != 1 or len(prompt_hashes) != 1 or len(configs) != 1:
        raise ValueError("Evaluator protocol is not uniform")
    formats = {row["sample_id"]: row["answer_format"] for row in rows}
    result = {
        "metric_status": "controlled_gpt4o_extracted_b3_oracle_reader",
        "population": {"samples": len(rows), "sample_ids": [row["sample_id"] for row in rows]},
        "metrics": category_metrics(rows),
        "per_sample": evaluate_answers(rows, formats, "api_extracted_answer")["per_sample"],
        "evaluator": {
            "requested_model": requested_models[0], "prompt_sha256": prompt_hashes[0],
            "config": json.loads(next(iter(configs))),
            "actual_models": sorted({row["api_extraction_model"] for row in rows}),
            "request_ids": [row["api_extraction_request_id"] for row in rows],
            "average_ms": statistics.fmean(float(row["api_extraction_ms"]) for row in rows),
            "total_prompt_tokens": sum(int((row.get("api_extraction_usage") or {}).get("prompt_tokens", 0)) for row in rows),
            "total_completion_tokens": sum(int((row.get("api_extraction_usage") or {}).get("completion_tokens", 0)) for row in rows),
            "failures": sum(bool(row.get("api_extraction_error")) for row in rows),
        },
    }
    write_json(output_path, result)
    return result


def normalize_component(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower().replace(",", "")).strip()


def gold_components(row: dict) -> list[str]:
    gold = row["gold_answer"]
    if row["answer_format"] == "List":
        try:
            value = ast.literal_eval(gold) if isinstance(gold, str) else gold
            if isinstance(value, list):
                return [normalize_component(item) for item in value]
        except (SyntaxError, ValueError):
            pass
    return [normalize_component(gold)]


def component_coverage(row: dict, text: str) -> dict:
    haystack = normalize_component(text)
    components = [component for component in gold_components(row) if component]
    found = [component for component in components if component in haystack]
    return {"gold_components": components, "found_components": found, "found_count": len(found),
            "total_components": len(components), "all_present": bool(components) and len(found) == len(components)}


def classify_error(row: dict, score: float) -> dict:
    parse_failed = any(not page.get("parse_success") for page in row["page_evidence"])
    coverage = component_coverage(row, row["evidence_pool_text"])
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if score > 0:
        category = "CORRECT"
    elif parse_failed:
        category = "H_JSON_PARSER_FAILURE"
    elif row["answer_format"] == "List" and 0 < coverage["found_count"] < coverage["total_components"]:
        category = "C_INCOMPLETE_LIST_EXTRACTION"
    elif coverage["all_present"]:
        arithmetic_terms = ("total", "difference", "less", "more", "percentage", "proportion", "compared")
        category = "E_ARITHMETIC_SYNTHESIS_ERROR" if any(t in row["question"].lower() for t in arithmetic_terms) else "B_EXTRACTION_CORRECT_SYNTHESIS_WRONG"
    elif "table" in sources:
        category = "D_TABLE_VISUAL_OR_ASSOCIATION_FAILURE"
    elif "chart" in sources or "figure" in sources:
        category = "F_VISUAL_RECOGNITION_FAILURE"
    else:
        category = "A_EXTRACTION_FAILURE_OR_G_UNKNOWN"
    return {"category": category, "automatic_post_hoc": True,
            "note": "Diagnostic heuristic only; no prediction or score was altered.", **coverage}


def analyze(
    frozen_direct_path: Path, direct_path: Path, structured_path: Path,
    comparison_output: Path, rescue_output: Path, error_output: Path,
    table_output: Path, cross_output: Path,
) -> dict:
    frozen, direct, structured = map(read_jsonl, (frozen_direct_path, direct_path, structured_path))
    frozen_ids, direct_ids, structured_ids = ([r["sample_id"] for r in rows] for rows in (frozen, direct, structured))
    if not (frozen_ids == direct_ids == structured_ids):
        raise ValueError("Frozen, Direct-Control and Structured populations differ")
    if any(not (f["audited_gold_pages"] == d["audited_gold_pages"] == s["audited_gold_pages"]) for f, d, s in zip(frozen, direct, structured)):
        raise ValueError("Gold-page equality failed")
    for rows in (frozen, direct, structured):
        if any(not row.get("api_extracted_answer") or row.get("api_extraction_error") for row in rows):
            raise ValueError("OpenAI extraction is incomplete")
    metrics = {"frozen_direct_32": category_metrics(frozen), "direct_control": category_metrics(direct), "structured": category_metrics(structured)}
    comparison = {
        "status": "controlled_direct64_vs_structured_primary; frozen_direct32_historical",
        "population": {"samples": len(direct), "sample_ids": direct_ids},
        "metrics": metrics,
        "deltas": {
            category: {
                "structured_minus_direct_control_acc": metrics["structured"][category]["acc"] - metrics["direct_control"][category]["acc"],
                "structured_minus_direct_control_f1": metrics["structured"][category]["f1"] - metrics["direct_control"][category]["f1"],
                "structured_minus_frozen_direct32_acc": metrics["structured"][category]["acc"] - metrics["frozen_direct_32"][category]["acc"],
                "structured_minus_frozen_direct32_f1": metrics["structured"][category]["f1"] - metrics["frozen_direct_32"][category]["f1"],
            } for category in CATEGORIES
        },
    }
    direct_scores = {r["sample_id"]: float(r["api_extracted_score"]) for r in direct}
    structured_scores = {r["sample_id"]: float(r["api_extracted_score"]) for r in structured}
    rescues, regressions, partial_up, partial_down, details = [], [], [], [], []
    for d, s in zip(direct, structured):
        sid, d_score, s_score = d["sample_id"], direct_scores[d["sample_id"]], structured_scores[d["sample_id"]]
        transition = classify_transition(d_score, s_score)
        if transition == "rescue": rescues.append(sid)
        if transition == "regression": regressions.append(sid)
        if transition == "partial_improvement": partial_up.append(sid)
        if transition == "partial_regression": partial_down.append(sid)
        if d_score != s_score:
            details.append({"sample_id": sid, "question": s["question"], "gold_answer": s["gold_answer"],
                            "audited_gold_pages": s["audited_gold_pages"], "evidence_sources": s["evidence_sources"],
                            "single_or_cross_page": "single_page" if len(s["audited_gold_pages"]) == 1 else "cross_page",
                            "direct_raw_prediction": d["prediction"], "structured_raw_prediction": s["prediction"],
                            "direct_extracted_answer": d["api_extracted_answer"], "structured_extracted_answer": s["api_extracted_answer"],
                            "direct_score": d_score, "structured_score": s_score, "page_evidence": s["page_evidence"]})
    rescue = {"rescue_count": len(rescues), "rescue_sample_ids": rescues,
              "regression_count": len(regressions), "regression_sample_ids": regressions,
              "net_rescue_minus_regression": len(rescues) - len(regressions),
              "partial_improvement_sample_ids": partial_up, "partial_regression_sample_ids": partial_down,
              "details": details}
    errors = []
    for row in structured:
        score = structured_scores[row["sample_id"]]
        errors.append({"sample_id": row["sample_id"], "question": row["question"], "score": score,
                       "answer_format": row["answer_format"], "evidence_sources": row["evidence_sources"],
                       **classify_error(row, score)})
    counts: dict[str, int] = {}
    for item in errors: counts[item["category"]] = counts.get(item["category"], 0) + 1
    error_analysis = {"status": "post_hoc_automatic_diagnostic_not_used_for_tuning", "counts": counts, "samples": errors}
    table = []
    for row in structured:
        if in_category(row, "table"):
            coverage = component_coverage(row, row["evidence_pool_text"])
            synthesis_coverage = component_coverage(row, row["prediction"])
            table.append({"sample_id": row["sample_id"], "question": row["question"], "gold_answer": row["gold_answer"],
                          "gold_pages": row["audited_gold_pages"], "page_evidence": row["page_evidence"],
                          "gold_components_in_evidence": coverage, "gold_components_preserved_by_synthesis": synthesis_coverage,
                          "final_prediction": row["prediction"], "extracted_answer": row["api_extracted_answer"],
                          "score": structured_scores[row["sample_id"]]})
    cross = []
    for d, row in zip(direct, structured):
        if in_category(row, "cross_page"):
            coverage = component_coverage(row, row["evidence_pool_text"])
            cross.append({"sample_id": row["sample_id"], "question": row["question"],
                          "gold_pages": row["audited_gold_pages"], "gold_page_count": len(row["audited_gold_pages"]),
                          "pages_marked_relevant": sum(bool(p.get("parsed", {}).get("relevant")) for p in row["page_evidence"] if p.get("parse_success")),
                          "evidence_items_per_page": {str(p["page_idx"]): len((p.get("parsed") or {}).get("evidence", [])) for p in row["page_evidence"]},
                          "all_gold_components_present_in_pool": coverage["all_present"], "component_coverage": coverage,
                          "direct_score": direct_scores[d["sample_id"]], "structured_score": structured_scores[row["sample_id"]]})
    f1_delta = comparison["deltas"]["overall"]["structured_minus_direct_control_f1"]
    text_delta = comparison["deltas"]["text_layout"]["structured_minus_direct_control_f1"]
    if f1_delta >= 0.02 and len(rescues) > len(regressions) and text_delta >= -0.05:
        decision = "STRUCTURED_READER_IMPROVES_ORACLE"
    elif f1_delta <= -0.02 or len(regressions) >= len(rescues) + 2:
        decision = "STRUCTURED_READER_HURTS_ORACLE"
    else:
        decision = "STRUCTURED_READER_NO_CLEAR_GAIN"
    comparison["decision"] = decision
    comparison["preregistered_decision_rule"] = "Improve: F1 delta >= +0.02, rescues > regressions, text/layout F1 delta >= -0.05. Hurt: F1 delta <= -0.02 or regressions >= rescues+2. Otherwise no clear gain."
    for path, value in ((comparison_output, comparison), (rescue_output, rescue), (error_output, error_analysis), (table_output, table), (cross_output, cross)):
        write_json(path, value)
    return {"comparison": comparison, "rescue": rescue, "error_analysis": error_analysis, "table": table, "cross": cross}
