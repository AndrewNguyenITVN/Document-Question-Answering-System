from __future__ import annotations

import json
import statistics
from pathlib import Path

from .answer_eval import evaluate_answers
from .dataset import MMLongBenchDoc
from .io_utils import read_jsonl
from .metrics import retrieval_metrics


def _compact(metrics: dict) -> dict:
    return {key: value for key, value in metrics.items() if key != "per_sample"}


def evaluate_audited_smoke(
    input_path: Path,
    registry_path: Path,
    dataset_root: Path,
    prediction_field: str,
) -> dict:
    rows = read_jsonl(input_path)
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    audited_rows = []
    excluded = []
    for row in rows:
        audit = registry["samples"][row["sample_id"]]
        if audit["status"] == "invalid_question_document_mismatch":
            excluded.append({"sample_id": row["sample_id"], "reason": audit["status"]})
        else:
            revised = dict(row)
            revised["gold_pages"] = audit["resolved_pages"]
            audited_rows.append(revised)

    retrieval = retrieval_metrics(audited_rows)
    retrieval["excluded_invalid_samples"] = excluded
    retrieval["average_retrieval_ms"] = statistics.fmean(float(r.get("retrieval_ms", 0)) for r in rows)

    ds = MMLongBenchDoc(dataset_root)
    formats = {sample.sample_id: sample.answer_format for sample in ds.samples}
    generation_all = evaluate_answers(rows, formats, prediction_field)
    invalid_ids = {item["sample_id"] for item in excluded}
    clean_rows = [row for row in rows if row["sample_id"] not in invalid_ids]
    generation_clean = evaluate_answers(clean_rows, formats, prediction_field)

    def subgroup(name: str, selected: list[dict]) -> dict:
        return {"name": name, **_compact(evaluate_answers(selected, formats, prediction_field))}

    answerable_rows = [row for row in clean_rows if registry["samples"][row["sample_id"]]["resolved_pages"]]
    unanswerable_rows = [row for row in clean_rows if not registry["samples"][row["sample_id"]]["resolved_pages"]]
    single_rows = [row for row in answerable_rows if len(registry["samples"][row["sample_id"]]["resolved_pages"]) == 1]
    cross_rows = [row for row in answerable_rows if len(registry["samples"][row["sample_id"]]["resolved_pages"]) > 1]
    hit3_rows = [row for row in answerable_rows if set(registry["samples"][row["sample_id"]]["resolved_pages"]) & set(row["retrieved_pages"][:3])]
    miss3_rows = [row for row in answerable_rows if row not in hit3_rows]

    def has_source(row: dict, *terms: str) -> bool:
        sources = " ".join(row.get("evidence_sources", [])).lower()
        return any(term in sources for term in terms)

    text_layout_rows = [row for row in answerable_rows if has_source(row, "text", "layout")]
    table_rows = [row for row in answerable_rows if has_source(row, "table")]
    chart_figure_rows = [row for row in answerable_rows if has_source(row, "chart", "figure")]
    is_openai = prediction_field == "api_extracted_answer"
    if is_openai:
        failed_ids = [row["sample_id"] for row in rows if row.get("api_extraction_error")]
        if failed_ids:
            raise ValueError(f"OpenAI extraction contains failed samples: {failed_ids}")
        config_fields = (
            "api_extraction_requested_model",
            "api_extraction_prompt_sha256",
            "api_extraction_config",
        )
        signatures = {
            json.dumps({field: row.get(field) for field in config_fields}, sort_keys=True)
            for row in rows
        }
        if len(signatures) != 1 or any(not row.get("api_extracted_answer") for row in rows):
            raise ValueError("OpenAI extraction is incomplete or does not use one pinned configuration")
        missing_scores = [row["sample_id"] for row in rows if row.get("api_extracted_score") is None]
        if missing_scores:
            raise ValueError(f"OpenAI extraction outputs are missing per-sample scores: {missing_scores}")
        extraction_resource = {
            "average_ms": statistics.fmean(float(row.get("api_extraction_ms", 0)) for row in rows),
            "total_prompt_tokens": sum(int((row.get("api_extraction_usage") or {}).get("prompt_tokens", 0)) for row in rows),
            "total_completion_tokens": sum(int((row.get("api_extraction_usage") or {}).get("completion_tokens", 0)) for row in rows),
            "models": sorted({row.get("api_extraction_model") for row in rows if row.get("api_extraction_model")}),
            "requested_models": sorted({row.get("api_extraction_requested_model") for row in rows if row.get("api_extraction_requested_model")}),
            "prompt_sha256": sorted({row.get("api_extraction_prompt_sha256") for row in rows if row.get("api_extraction_prompt_sha256")}),
            "config": json.loads(next(iter(signatures))),
            "failures": sum(bool(row.get("api_extraction_error")) for row in rows),
        }
    else:
        extraction_resource = {
            "average_ms": statistics.fmean(float(row.get("local_extraction_ms", 0)) for row in rows),
            "peak_vram_mb": max(float(row.get("local_extraction_peak_vram_mb", 0)) for row in rows),
        }
    return {
        "metric_status": "audited",
        "retrieval": retrieval,
        "generation": {
            "protocol": "Official MMLongBench-Doc GPT-4o answer extraction and scoring" if is_openai else "MMLongBench-Doc scoring rules after deterministic local Qwen answer extraction",
            "prediction_field": prediction_field,
            "official_extractor_protocol": is_openai,
            "leaderboard_comparable": False,
            "comparability_note": "Uses the official GPT-4o extraction prompt and scoring rules, but this audited 50-sample subset is not the full leaderboard population." if is_openai else "The benchmark uses GPT-4o for answer extraction. This run substitutes local Qwen2.5-VL-3B-Instruct, so ACC/F1 are reproducible local metrics, not official leaderboard numbers.",
            "all_50": generation_all,
            "clean_49_excluding_confirmed_invalid_question": generation_clean,
            "subgroups_clean_49": [
                subgroup("answerable", answerable_rows),
                subgroup("unanswerable", unanswerable_rows),
                subgroup("single_page", single_rows),
                subgroup("cross_page", cross_rows),
                subgroup("text_layout", text_layout_rows),
                subgroup("table", table_rows),
                subgroup("chart_figure", chart_figure_rows),
                subgroup("answerable_hit_at_3", hit3_rows),
                subgroup("answerable_miss_at_3", miss3_rows),
            ],
            "answer_extraction_resource": extraction_resource,
        },
    }


def write_audited_metrics(input_path: Path, registry_path: Path, dataset_root: Path, output_path: Path, prediction_field: str) -> None:
    result = evaluate_audited_smoke(input_path, registry_path, dataset_root, prediction_field)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {
        "output": str(output_path),
        "retrieval": {k: v for k, v in result["retrieval"].items() if not k.startswith("per_")},
        "generation_all_50": {k: v for k, v in result["generation"]["all_50"].items() if k != "per_sample"},
        "generation_clean_49": {k: v for k, v in result["generation"]["clean_49_excluding_confirmed_invalid_question"].items() if k != "per_sample"},
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
