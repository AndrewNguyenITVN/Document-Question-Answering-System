from __future__ import annotations

import json
import statistics
from pathlib import Path

from .answer_eval import evaluate_answers
from .dataset import MMLongBenchDoc
from .io_utils import read_jsonl


def _compact(metrics: dict) -> dict:
    return {key: value for key, value in metrics.items() if key != "per_sample"}


def compare_oracle(
    b1_path: Path,
    oracle_path: Path,
    registry_path: Path,
    dataset_root: Path,
    output_path: Path,
    prediction_field: str = "local_extracted_answer",
) -> None:
    b1_rows = {row["sample_id"]: row for row in read_jsonl(b1_path)}
    oracle_rows = {row["sample_id"]: row for row in read_jsonl(oracle_path)}
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    ds = MMLongBenchDoc(dataset_root)
    formats = {sample.sample_id: sample.answer_format for sample in ds.samples}
    valid_ids = [
        sid for sid, audit in registry["samples"].items()
        if audit.get("include_in_retrieval_metrics", False) and audit["resolved_pages"]
    ]
    missing = [sid for sid in valid_ids if sid not in b1_rows or sid not in oracle_rows]
    if missing:
        raise ValueError(f"Missing B1/Oracle predictions for: {missing}")
    b1 = [b1_rows[sid] for sid in valid_ids]
    oracle = [oracle_rows[sid] for sid in valid_ids]
    if any(row.get("error") for row in oracle):
        failed = [row["sample_id"] for row in oracle if row.get("error")]
        raise ValueError(f"Primary Oracle contains failed samples: {failed}")
    is_openai = prediction_field == "api_extracted_answer"
    if is_openai:
        failed_extractions = [
            sid for sid in valid_ids
            if b1_rows[sid].get("api_extraction_error") or oracle_rows[sid].get("api_extraction_error")
        ]
        if failed_extractions:
            raise ValueError(f"OpenAI extraction contains failed samples: {failed_extractions}")
        config_fields = (
            "api_extraction_requested_model",
            "api_extraction_prompt_sha256",
            "api_extraction_config",
        )
        signatures = {
            json.dumps({field: rows[sid].get(field) for field in config_fields}, sort_keys=True)
            for rows in (b1_rows, oracle_rows)
            for sid in valid_ids
        }
        if len(signatures) != 1:
            raise ValueError("OpenAI extraction configuration differs between B1 and Oracle")
        missing_scores = [
            sid for rows in (b1_rows, oracle_rows) for sid in valid_ids
            if rows[sid].get("api_extracted_score") is None
        ]
        if missing_scores:
            raise ValueError(f"OpenAI extraction outputs are missing per-sample scores: {missing_scores}")

    def metrics_for(rows: list[dict]) -> dict:
        return evaluate_answers(rows, formats, prediction_field)

    b1_all, oracle_all = metrics_for(b1), metrics_for(oracle)
    b1_score = {x["sample_id"]: x["score"] for x in b1_all["per_sample"]}
    oracle_score = {x["sample_id"]: x["score"] for x in oracle_all["per_sample"]}

    def select_ids(kind: str) -> list[str]:
        chosen = []
        for sid in valid_ids:
            audit = registry["samples"][sid]
            row = b1_rows[sid]
            sources = " ".join(row.get("evidence_sources", [])).lower()
            if kind == "single_page" and len(audit["resolved_pages"]) == 1:
                chosen.append(sid)
            elif kind == "cross_page" and len(audit["resolved_pages"]) > 1:
                chosen.append(sid)
            elif kind == "text_layout" and ("text" in sources or "layout" in sources):
                chosen.append(sid)
            elif kind == "table" and "table" in sources:
                chosen.append(sid)
            elif kind == "chart_figure" and ("chart" in sources or "figure" in sources):
                chosen.append(sid)
        return chosen

    comparison = {}
    for kind in ("all", "single_page", "cross_page", "text_layout", "table", "chart_figure"):
        ids = valid_ids if kind == "all" else select_ids(kind)
        b1_metrics = metrics_for([b1_rows[sid] for sid in ids])
        oracle_metrics = metrics_for([oracle_rows[sid] for sid in ids])
        comparison[kind] = {
            "samples": len(ids),
            "b1": _compact(b1_metrics),
            "oracle": _compact(oracle_metrics),
            "oracle_3b_minus_b1": {
                "acc": oracle_metrics["acc"] - b1_metrics["acc"],
                "f1": oracle_metrics["f1"] - b1_metrics["f1"],
            },
        }

    groups = {"A": [], "B": [], "C": [], "D": []}
    per_sample = []
    for sid in valid_ids:
        audit = registry["samples"][sid]
        retrieved = b1_rows[sid]["retrieved_pages"][:3]
        hit = bool(set(audit["resolved_pages"]) & set(retrieved))
        b1_correct = b1_score[sid] > 0.0
        oracle_correct = oracle_score[sid] > 0.0
        group = "A" if hit and b1_correct else "B" if hit else "C" if oracle_correct else "D"
        groups[group].append(sid)
        per_sample.append({
            "sample_id": sid,
            "retrieval_hit_at_3": hit,
            "b1_score": b1_score[sid],
            "oracle_score": oracle_score[sid],
            "b1_raw_prediction": b1_rows[sid].get("prediction", ""),
            "oracle_raw_prediction": oracle_rows[sid].get("prediction", ""),
            "b1_extracted_answer": b1_rows[sid].get(prediction_field, ""),
            "oracle_extracted_answer": oracle_rows[sid].get(prediction_field, ""),
            "b1_stored_api_score": b1_rows[sid].get("api_extracted_score") if is_openai else None,
            "oracle_stored_api_score": oracle_rows[sid].get("api_extracted_score") if is_openai else None,
            "group": group,
        })
    decomposition = {
        key: {"count": len(ids), "rate": len(ids) / len(valid_ids), "sample_ids": ids}
        for key, ids in groups.items()
    }
    resource = {
        "average_generation_ms": statistics.fmean(float(row["generation_ms"]) for row in oracle),
        "peak_vram_mb": max(float(row["peak_vram_mb"]) for row in oracle),
        "failures": sum(bool(row.get("error")) for row in oracle),
        "oom": sum(bool(row.get("oom")) for row in oracle),
        "visual_tokens_per_page": sorted({row["visual_tokens_per_page"] for row in oracle}),
        "max_new_tokens": sorted({row["max_new_tokens"] for row in oracle}),
    }
    result = {
        "metric_status": "controlled_gpt4o_extracted_b1_vs_oracle_3b" if is_openai else "local_extracted_oracle_diagnostic",
        "official_extracted_status": "GPT4O_API_EXTRACTION_COMPLETED" if is_openai else "NOT_RUN_NO_OPENAI_API_KEY",
        "population": {
            "total_smoke_samples": len(registry["samples"]),
            "answerable_oracle_samples": len(valid_ids),
            "unanswerable_excluded": sum(audit["status"] == "unanswerable_no_evidence" for audit in registry["samples"].values()),
            "invalid_missing_excluded": sum(audit["status"] == "invalid_question_document_mismatch" for audit in registry["samples"].values()),
        },
        "comparison": comparison,
        "controlled_settings": {
            "same_audited_eligible_population": True,
            "same_answer_extractor_and_scorer": True,
            "prediction_field": prediction_field,
            "extractor_requested_models": sorted({
                rows[sid].get("api_extraction_requested_model")
                for rows in (b1_rows, oracle_rows) for sid in valid_ids
                if rows[sid].get("api_extraction_requested_model")
            }) if is_openai else [],
            "extractor_prompt_sha256": sorted({
                rows[sid].get("api_extraction_prompt_sha256")
                for rows in (b1_rows, oracle_rows) for sid in valid_ids
                if rows[sid].get("api_extraction_prompt_sha256")
            }) if is_openai else [],
        },
        "error_decomposition": decomposition,
        "correct_definition": "per-sample MMLongBench score > 0; retrieval hit means any audited gold page appears in B1 top-3",
        "oracle_resource": resource,
        "per_sample": per_sample,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(output_path), "comparison": comparison, "error_decomposition": decomposition, "oracle_resource": resource}, indent=2, ensure_ascii=False))


def compare_resolutions(
    inputs: dict[int, Path],
    sample_ids_path: Path,
    dataset_root: Path,
    output_path: Path,
) -> None:
    sample_ids_payload = json.loads(sample_ids_path.read_text(encoding="utf-8"))
    sample_ids = sample_ids_payload["sample_ids"]
    ds = MMLongBenchDoc(dataset_root)
    formats = {sample.sample_id: sample.answer_format for sample in ds.samples}
    result = {
        "scope": "fixed optional Oracle resolution diagnostic subset",
        "selection_policy": sample_ids_payload.get("selection_policy"),
        "sample_ids": sample_ids,
        "runs": {},
        "per_sample": [],
    }
    rows_by_resolution = {}
    for resolution, path in sorted(inputs.items()):
        by_id = {row["sample_id"]: row for row in read_jsonl(path)}
        missing = [sid for sid in sample_ids if sid not in by_id]
        if missing:
            raise ValueError(f"Resolution {resolution} missing samples: {missing}")
        rows = [by_id[sid] for sid in sample_ids]
        rows_by_resolution[resolution] = rows
        metrics = evaluate_answers(rows, formats, "local_extracted_answer")
        result["runs"][str(resolution)] = {
            **_compact(metrics),
            "average_generation_ms": statistics.fmean(float(row["generation_ms"]) for row in rows),
            "peak_vram_mb": max(float(row["peak_vram_mb"]) for row in rows),
            "failures": sum(bool(row.get("error")) for row in rows),
            "oom": sum(bool(row.get("oom")) for row in rows),
        }
    base = result["runs"]["512"]
    for resolution, metrics in result["runs"].items():
        metrics["gain_vs_512"] = {"acc": metrics["acc"] - base["acc"], "f1": metrics["f1"] - base["f1"]}

    scored = {
        resolution: {x["sample_id"]: x["score"] for x in evaluate_answers(rows, formats, "local_extracted_answer")["per_sample"]}
        for resolution, rows in rows_by_resolution.items()
    }
    for sid in sample_ids:
        result["per_sample"].append({
            "sample_id": sid,
            "scores": {str(resolution): scores[sid] for resolution, scores in scored.items()},
            "predictions": {str(resolution): next(row["local_extracted_answer"] for row in rows_by_resolution[resolution] if row["sample_id"] == sid) for resolution in rows_by_resolution},
        })
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(output_path), "runs": result["runs"]}, indent=2, ensure_ascii=False))


def compare_readers(
    reader_3b_path: Path,
    reader_7b_path: Path,
    telemetry_3b_path: Path,
    registry_path: Path,
    dataset_root: Path,
    metrics_3b_path: Path | None,
    metrics_7b_path: Path,
    comparison_path: Path,
    prediction_field: str = "local_extracted_answer",
) -> None:
    """Compare Oracle readers on the same audited population and scorer."""
    rows_3b = {row["sample_id"]: row for row in read_jsonl(reader_3b_path)}
    rows_7b = {row["sample_id"]: row for row in read_jsonl(reader_7b_path)}
    telemetry_3b = {row["sample_id"]: row for row in read_jsonl(telemetry_3b_path)}
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    ds = MMLongBenchDoc(dataset_root)
    formats = {sample.sample_id: sample.answer_format for sample in ds.samples}
    valid_ids = [
        sid for sid, audit in registry["samples"].items()
        if audit.get("include_in_retrieval_metrics", False) and audit["resolved_pages"]
    ]
    is_openai = prediction_field == "api_extracted_answer"
    for name, rows in (("3B", rows_3b), ("7B", rows_7b), ("3B telemetry", telemetry_3b)):
        missing = [sid for sid in valid_ids if sid not in rows]
        if missing:
            raise ValueError(f"{name} missing samples: {missing}")
    if prediction_field == "api_extracted_answer":
        failed_extractions = [
            sid for sid in valid_ids
            if rows_3b[sid].get("api_extraction_error") or rows_7b[sid].get("api_extraction_error")
        ]
        if failed_extractions:
            raise ValueError(f"OpenAI extraction contains failed samples: {failed_extractions}")
        config_fields = (
            "api_extraction_requested_model",
            "api_extraction_prompt_sha256",
            "api_extraction_config",
        )
        signatures = {
            json.dumps({field: rows[sid].get(field) for field in config_fields}, sort_keys=True)
            for rows in (rows_3b, rows_7b)
            for sid in valid_ids
        }
        if len(signatures) != 1:
            raise ValueError("OpenAI extraction configuration differs between reader populations")
        missing_scores = [
            sid for rows in (rows_3b, rows_7b) for sid in valid_ids
            if rows[sid].get("api_extracted_score") is None
        ]
        if missing_scores:
            raise ValueError(f"OpenAI extraction outputs are missing per-sample scores: {missing_scores}")

    def group_ids(kind: str) -> list[str]:
        selected = []
        for sid in valid_ids:
            audit = registry["samples"][sid]
            sources = " ".join(rows_7b[sid].get("evidence_sources", [])).lower()
            if kind == "all":
                selected.append(sid)
            elif kind == "single_page" and len(audit["resolved_pages"]) == 1:
                selected.append(sid)
            elif kind == "cross_page" and len(audit["resolved_pages"]) > 1:
                selected.append(sid)
            elif kind == "text_layout" and ("text" in sources or "layout" in sources):
                selected.append(sid)
            elif kind == "table" and "table" in sources:
                selected.append(sid)
            elif kind == "chart_figure" and ("chart" in sources or "figure" in sources):
                selected.append(sid)
        return selected

    def score(rows: dict[str, dict], ids: list[str]) -> dict:
        return _compact(evaluate_answers([rows[sid] for sid in ids], formats, prediction_field))

    groups = {}
    for kind in ("all", "single_page", "cross_page", "text_layout", "table", "chart_figure"):
        ids = group_ids(kind)
        three = score(rows_3b, ids)
        seven = score(rows_7b, ids)
        groups[kind] = {
            "samples": len(ids),
            "reader_3b": three,
            "reader_7b": seven,
            "gain_7b_minus_3b": {
                "acc": seven["acc"] - three["acc"],
                "f1": seven["f1"] - three["f1"],
            },
        }

    def resource(rows: dict[str, dict], telemetry_rows: dict[str, dict] | None = None) -> dict:
        source = telemetry_rows or rows
        selected = [source[sid] for sid in valid_ids]
        return {
            "samples_attempted": len(valid_ids),
            "samples_completed": sum(not bool(row.get("error")) and bool(row.get("prediction", "").strip()) for row in selected),
            "completion_rate": sum(not bool(row.get("error")) and bool(row.get("prediction", "").strip()) for row in selected) / len(valid_ids),
            "average_generation_ms": statistics.fmean(float(row["generation_ms"]) for row in selected),
            "max_generation_ms": max(float(row["generation_ms"]) for row in selected),
            "max_cuda_memory_allocated_mb": max(float(row.get("max_cuda_memory_allocated_mb", 0)) for row in selected),
            "max_cuda_memory_reserved_mb": max(float(row.get("max_cuda_memory_reserved_mb", row.get("peak_vram_mb", 0))) for row in selected),
            "failures": sum(bool(row.get("error")) for row in selected),
            "oom": sum(bool(row.get("oom")) for row in selected),
            "parameter_devices": sorted({device for row in selected for device in row.get("model_parameter_devices", [])}),
        }

    resource_3b = resource(rows_3b, telemetry_3b)
    resource_7b = resource(rows_7b)
    all_3b = evaluate_answers([rows_3b[sid] for sid in valid_ids], formats, prediction_field)
    all_7b = evaluate_answers([rows_7b[sid] for sid in valid_ids], formats, prediction_field)
    score_3b = {row["sample_id"]: row["score"] for row in all_3b["per_sample"]}
    score_7b = {row["sample_id"]: row["score"] for row in all_7b["per_sample"]}
    per_sample = [
        {
            "sample_id": sid,
            "score_3b": score_3b[sid],
            "score_7b": score_7b[sid],
            "delta_7b_minus_3b": score_7b[sid] - score_3b[sid],
            "prediction_3b": rows_3b[sid].get(prediction_field, ""),
            "prediction_7b": rows_7b[sid].get(prediction_field, ""),
            "raw_prediction_3b": rows_3b[sid].get("prediction", ""),
            "raw_prediction_7b": rows_7b[sid].get("prediction", ""),
            "stored_api_score_3b": rows_3b[sid].get("api_extracted_score") if is_openai else None,
            "stored_api_score_7b": rows_7b[sid].get("api_extracted_score") if is_openai else None,
        }
        for sid in valid_ids
    ]
    def reader_metrics(reader: str, grouped_key: str, resource_values: dict, rows: dict[str, dict]) -> dict:
        return {
            "metric_status": "gpt4o_extracted_reader_ablation" if is_openai else "local_extracted_reader_ablation",
            "official_extracted_status": "GPT4O_API_EXTRACTION_COMPLETED" if is_openai else "NOT_RUN_NO_OPENAI_API_KEY",
            "reader": reader,
            "population": {"audited_oracle_samples": len(valid_ids)},
            "groups": {kind: {"samples": value["samples"], **value[grouped_key]} for kind, value in groups.items()},
            "resource": resource_values,
            "settings": {"visual_tokens_per_page": 512, "max_new_tokens": 32, "do_sample": False},
            "answer_extraction": {
                "prediction_field": prediction_field,
                "models": sorted({rows[sid].get("api_extraction_model") for sid in valid_ids if rows[sid].get("api_extraction_model")}) if is_openai else ["Qwen/Qwen2.5-VL-3B-Instruct"],
                "prompt": "eval/prompt_for_answer_extraction.md" if is_openai else None,
            },
        }

    metrics_3b = reader_metrics(
        "Qwen/Qwen2.5-VL-3B-Instruct NF4 4-bit", "reader_3b", resource_3b, rows_3b
    )
    metrics_7b = reader_metrics(
        "Qwen/Qwen2.5-VL-7B-Instruct NF4 4-bit", "reader_7b", resource_7b, rows_7b
    )
    comparison = {
        "metric_status": "controlled_gpt4o_extracted_reader_ablation" if is_openai else "controlled_local_reader_ablation",
        "population": {"same_audited_oracle_samples": len(valid_ids), "sample_ids": valid_ids},
        "controlled_settings": {
            "same_gold_pages": True,
            "same_prompt": True,
            "same_visual_tokens_per_page": 512,
            "same_max_new_tokens": 32,
            "same_do_sample": False,
            "same_answer_extractor_and_scorer": True,
            "prediction_field": prediction_field,
            "extractor_models": sorted({
                rows[sid].get("api_extraction_model")
                for rows in (rows_3b, rows_7b)
                for sid in valid_ids
                if rows[sid].get("api_extraction_model")
            }) if is_openai else ["Qwen/Qwen2.5-VL-3B-Instruct"],
            "extractor_requested_models": sorted({
                rows[sid].get("api_extraction_requested_model")
                for rows in (rows_3b, rows_7b)
                for sid in valid_ids
                if rows[sid].get("api_extraction_requested_model")
            }) if is_openai else [],
            "extractor_prompt_sha256": sorted({
                rows[sid].get("api_extraction_prompt_sha256")
                for rows in (rows_3b, rows_7b)
                for sid in valid_ids
                if rows[sid].get("api_extraction_prompt_sha256")
            }) if is_openai else [],
        },
        "groups": groups,
        "resource": {
            "reader_3b": resource_3b,
            "reader_7b": resource_7b,
            "generation_latency_ratio_7b_over_3b": resource_7b["average_generation_ms"] / resource_3b["average_generation_ms"],
            "allocated_memory_delta_mb": resource_7b["max_cuda_memory_allocated_mb"] - resource_3b["max_cuda_memory_allocated_mb"],
            "reserved_memory_delta_mb": resource_7b["max_cuda_memory_reserved_mb"] - resource_3b["max_cuda_memory_reserved_mb"],
        },
        "per_sample": per_sample,
    }
    metrics_7b_path.parent.mkdir(parents=True, exist_ok=True)
    if metrics_3b_path is not None:
        metrics_3b_path.write_text(json.dumps(metrics_3b, indent=2, ensure_ascii=False), encoding="utf-8")
    metrics_7b_path.write_text(json.dumps(metrics_7b, indent=2, ensure_ascii=False), encoding="utf-8")
    comparison_path.write_text(json.dumps(comparison, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"metrics_3b": str(metrics_3b_path) if metrics_3b_path else None, "metrics_7b": str(metrics_7b_path), "comparison": str(comparison_path), "all": groups["all"], "resource": comparison["resource"]}, indent=2, ensure_ascii=False))
