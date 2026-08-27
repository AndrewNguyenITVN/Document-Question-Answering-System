from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import OUTPUTS, SYSTEMS, config, page_inputs, raw_predictions
from .frozen import verify_frozen
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file, write_json
from .reader import FrozenReader64


def _validate_prefix(existing: list[dict], pages: list[dict], system: str, cfg: dict) -> None:
    if len(existing) > len(pages):
        raise RuntimeError("Raw checkpoint has too many rows")
    for old, page in zip(existing, pages):
        if old["sample_id"] != page["sample_id"] or old["reader_input_identity"] != page["reader_input_identity"]:
            raise RuntimeError("Raw checkpoint identity mismatch")
        if old["system"] != system or old["reader_config_hash"] != cfg["reader_config_sha256"]:
            raise RuntimeError("Raw checkpoint config mismatch")


def _base_row(page: dict, system: str, cfg: dict) -> dict:
    return {
        "sample_id": page["sample_id"],
        "doc_id": page["doc_id"],
        "system": system,
        "question": page["question"],
        "question_hash": page["question_hash"],
        "ordered_pages": page["ordered_pages"],
        "ordered_png_paths": page["ordered_png_paths"],
        "page_image_sha256": page["page_image_sha256"],
        "page_set_sha256": page["page_set_sha256"],
        "reader_input_identity": page["reader_input_identity"],
        "reader_config_hash": cfg["reader_config_sha256"],
        "reader_prompt_hash": cfg["reader_prompt_sha256"],
        "reader_model": cfg["model"],
        "reader_revision": cfg["revision"],
        "quantization": cfg["quantization"],
        "processor": cfg["processor"],
        "visual_tokens_per_page": cfg["visual_tokens_per_page"],
        "max_new_tokens": cfg["max_new_tokens"],
        "do_sample": cfg["do_sample"],
        "raw_prediction": "",
        "generation_tokens": 0,
        "latency_ms": 0.0,
        "cuda_telemetry": {"max_allocated_mb": 0.0, "max_reserved_mb": 0.0},
        "status": "pending",
        "error": None,
        "oom": False,
        "prediction_reused": False,
        "prediction_reuse_source": None,
        "original_generation_system": system,
    }


def generate(system: str) -> dict:
    system = system.upper()
    if system not in SYSTEMS:
        raise ValueError(system)
    verify_frozen()
    reader_cfg = config()["reader"]
    pages = read_jsonl(page_inputs(system))
    if len(pages) != 150:
        raise RuntimeError("Run prepare_f12.py before generation")
    output = raw_predictions(system)
    existing = read_jsonl(output)
    _validate_prefix(existing, pages, system, reader_cfg)
    run_id = datetime.now(timezone.utc).isoformat()
    append_jsonl(
        OUTPUTS / "f12_generation_runs.jsonl",
        {"run_id": run_id, "system": system, "event": "started", "existing_rows": len(existing)},
    )
    c5 = {row["sample_id"]: row for row in read_jsonl(raw_predictions("C5"))} if system == "S3" else {}
    c3 = {row["sample_id"]: row for row in read_jsonl(raw_predictions("C3"))} if system == "S3" else {}
    reader = None
    completed = list(existing)
    for page in pages[len(existing) :]:
        base = _base_row(page, system, reader_cfg)
        source = None
        source_name = None
        if system == "S3":
            for candidate_name, candidates in (("C5", c5), ("C3", c3)):
                candidate = candidates.get(page["sample_id"])
                if candidate and candidate["reader_input_identity"] == page["reader_input_identity"]:
                    source, source_name = candidate, candidate_name
                    break
        if source is not None:
            row = {
                **base,
                "raw_prediction": source["raw_prediction"],
                "generation_tokens": source["generation_tokens"],
                "latency_ms": source["latency_ms"],
                "cuda_telemetry": source["cuda_telemetry"],
                "status": "completed",
                "prediction_reused": True,
                "prediction_reuse_source": source_name,
                "original_generation_system": source.get("original_generation_system", source_name),
                "reader_environment": source["reader_environment"],
            }
        else:
            if reader is None:
                reader = FrozenReader64(reader_cfg)
            try:
                prediction, telemetry = reader.answer(page["question"], page["ordered_png_paths"], reader_cfg)
                row = {**base, **telemetry, "raw_prediction": prediction, "status": "completed", "reader_environment": reader.environment}
            except RuntimeError as exc:
                row = {
                    **base,
                    "status": "failed",
                    "error": f"{type(exc).__name__}: {exc}",
                    "oom": "out of memory" in str(exc).lower(),
                    "reader_environment": reader.environment,
                }
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({key: row[key] for key in ("sample_id", "system", "reader_input_identity", "raw_prediction", "status")})
        append_jsonl(output, row)
        completed.append(row)
        if len(completed) % 20 == 0 or len(completed) == 150 or row["status"] != "completed":
            print(json.dumps({"system": system, "completed": len(completed), "reused": sum(x["prediction_reused"] for x in completed), "status": row["status"]}), flush=True)
        if row["status"] != "completed":
            raise RuntimeError(f"{system} generation failed at {row['sample_id']}")
    if len(completed) != 150 or any(row["status"] != "completed" for row in completed):
        raise RuntimeError(f"{system} logical predictions incomplete")
    append_jsonl(
        OUTPUTS / "f12_generation_runs.jsonl",
        {"run_id": run_id, "system": system, "event": "completed", "final_rows": len(completed)},
    )
    return {
        "system": system,
        "logical_predictions": len(completed),
        "unique_reader_calls": sum(not row["prediction_reused"] for row in completed),
        "reused_calls": sum(row["prediction_reused"] for row in completed),
        "raw_sha256": sha256_file(output),
    }


def lock_raw_predictions() -> dict:
    frozen = verify_frozen()
    if any((OUTPUTS / f"f12_{system.lower()}_openai_extracted.jsonl").exists() for system in SYSTEMS):
        raise RuntimeError("Extraction output exists before raw lock")
    summaries = {}
    for system in SYSTEMS:
        rows = read_jsonl(raw_predictions(system))
        if len(rows) != 150 or any(row["status"] != "completed" for row in rows):
            raise RuntimeError(f"Cannot lock incomplete {system}")
        expected = read_jsonl(page_inputs(system))
        if [row["reader_input_identity"] for row in rows] != [row["reader_input_identity"] for row in expected]:
            raise RuntimeError(f"Raw/page identity mismatch {system}")
        summaries[system] = {
            "rows": 150,
            "raw_sha256": sha256_file(raw_predictions(system)),
            "page_inputs_sha256": sha256_file(page_inputs(system)),
            "unique_reader_calls": sum(not row["prediction_reused"] for row in rows),
            "reused_calls": sum(row["prediction_reused"] for row in rows),
        }
    s3_rows = read_jsonl(raw_predictions("S3"))
    audit = read_json(OUTPUTS / "f12_prediction_reuse_audit.json")
    audit.update(
        {
            "status": "RAW_GENERATION_COMPLETE",
            "C3_unique_calls": summaries["C3"]["unique_reader_calls"],
            "C5_unique_calls": summaries["C5"]["unique_reader_calls"],
            "S3_unique_calls": summaries["S3"]["unique_reader_calls"],
            "S3_reused_from_C5": sum(row["prediction_reuse_source"] == "C5" for row in s3_rows),
            "other_exact_identity_reuse_count": sum(row["prediction_reuse_source"] not in (None, "C5") for row in s3_rows),
            "all_reuse_identity_verified": all(row["prediction_reused"] == (row["prediction_reuse_source"] is not None) for row in s3_rows),
        }
    )
    write_json(OUTPUTS / "f12_prediction_reuse_audit.json", audit)
    from .frozen import git

    lock = {
        "schema_version": 1,
        "status": "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_sha256": frozen["protocol_sha256"],
        "population_sha256": frozen["population_sha256"],
        "f11_page_artifact_sha256": {system: frozen[f"f11_{system.lower()}_pages_sha256"] for system in SYSTEMS},
        "reader_prompt_sha256": config()["reader"]["reader_prompt_sha256"],
        "reader_config_sha256": config()["reader"]["reader_config_sha256"],
        "git_commit_before_raw_lock": git("rev-parse", "HEAD"),
        "systems": summaries,
        "gold_or_evaluator_loaded_during_generation": False,
    }
    write_json(OUTPUTS / "F12_RAW_PREDICTIONS_LOCK.json", lock)
    return lock
