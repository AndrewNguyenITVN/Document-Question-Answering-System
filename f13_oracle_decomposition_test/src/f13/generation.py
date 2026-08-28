from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from .config import F12_ROOT, ORACLE_INPUTS, ORACLE_RAW, OUTPUTS, SYSTEMS, config, f12_raw
from .frozen import git, verify_frozen
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file, write_json

F12_SOURCE = F12_ROOT / "src"
if str(F12_SOURCE) not in sys.path:
    sys.path.insert(0, str(F12_SOURCE))
from f12.reader import FrozenReader64  # noqa: E402


def _base(page: dict, reader_cfg: dict) -> dict:
    return {
        "sample_id": page["sample_id"], "doc_id": page["doc_id"], "system": "ORACLE",
        "question": page["question"], "question_hash": page["question_hash"],
        "audited_gold_pages": page["audited_gold_pages"], "ordered_pages": page["ordered_pages"],
        "ordered_png_paths": page["ordered_png_paths"], "page_image_sha256": page["page_image_sha256"],
        "gold_page_count": page["gold_page_count"], "page_set_sha256": page["page_set_sha256"],
        "reader_input_identity": page["reader_input_identity"], "reader_config_hash": reader_cfg["reader_config_sha256"],
        "reader_prompt_hash": reader_cfg["reader_prompt_sha256"], "reader_model": reader_cfg["model"],
        "reader_revision": reader_cfg["revision"], "quantization": reader_cfg["quantization"],
        "processor": reader_cfg["processor"], "visual_tokens_per_page": reader_cfg["visual_tokens_per_page"],
        "max_new_tokens": reader_cfg["max_new_tokens"], "do_sample": reader_cfg["do_sample"],
        "raw_prediction": "", "generation_tokens": 0, "latency_ms": 0.0,
        "cuda_telemetry": {"max_allocated_mb": 0.0, "max_reserved_mb": 0.0},
        "status": "pending", "error": None, "oom": False, "prediction_reused": False,
        "prediction_reuse_source": None, "original_generation_system": "ORACLE",
    }


def _validate_prefix(existing: list[dict], pages: list[dict]) -> None:
    if len(existing) > len(pages):
        raise RuntimeError("Oracle checkpoint has too many rows")
    for old, page in zip(existing, pages):
        if old["sample_id"] != page["sample_id"] or old["reader_input_identity"] != page["reader_input_identity"]:
            raise RuntimeError("Oracle checkpoint identity mismatch")


def generate() -> dict:
    verify_frozen()
    reader_cfg = config()["reader"]
    pages = read_jsonl(ORACLE_INPUTS)
    if len(pages) != 150:
        raise RuntimeError("Run prepare_f13.py first")
    existing = read_jsonl(ORACLE_RAW)
    _validate_prefix(existing, pages)
    run_id = datetime.now(timezone.utc).isoformat()
    append_jsonl(OUTPUTS / "f13_generation_runs.jsonl", {"run_id": run_id, "event": "started", "existing_rows": len(existing)})
    frozen_raw = {system: {row["sample_id"]: row for row in read_jsonl(f12_raw(system))} for system in SYSTEMS}
    reader = None
    completed = list(existing)
    for page in pages[len(existing):]:
        row = _base(page, reader_cfg)
        source_name = page.get("reuse_source")
        source = frozen_raw[source_name].get(page["sample_id"]) if source_name else None
        if source is not None:
            if source["reader_input_identity"] != page["reader_input_identity"]:
                raise RuntimeError("Unsafe Oracle reuse identity mismatch")
            row.update({
                "raw_prediction": source["raw_prediction"], "generation_tokens": source["generation_tokens"],
                "latency_ms": source["latency_ms"], "cuda_telemetry": source["cuda_telemetry"], "status": "completed",
                "prediction_reused": True, "prediction_reuse_source": source_name,
                "original_generation_system": source.get("original_generation_system", source_name),
                "reader_environment": source["reader_environment"],
            })
        else:
            if reader is None:
                reader = FrozenReader64(reader_cfg)
            try:
                prediction, telemetry = reader.answer(page["question"], page["ordered_png_paths"], reader_cfg)
                row.update({**telemetry, "raw_prediction": prediction, "status": "completed", "reader_environment": reader.environment})
            except RuntimeError as exc:
                row.update({
                    "status": "ORACLE_RUNTIME_FAILURE", "error": f"{type(exc).__name__}: {exc}",
                    "oom": "out of memory" in str(exc).lower(), "reader_environment": reader.environment,
                })
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({key: row[key] for key in ("sample_id", "system", "reader_input_identity", "raw_prediction", "status")})
        append_jsonl(ORACLE_RAW, row)
        completed.append(row)
        if len(completed) % 20 == 0 or len(completed) == 150 or row["status"] != "completed":
            print(json.dumps({"system": "ORACLE", "completed": len(completed), "reused": sum(x["prediction_reused"] for x in completed), "status": row["status"]}), flush=True)
    if len(completed) != 150:
        raise RuntimeError("Oracle logical records incomplete")
    append_jsonl(OUTPUTS / "f13_generation_runs.jsonl", {"run_id": run_id, "event": "completed", "final_rows": 150})
    return {
        "logical_predictions": 150, "unique_reader_calls": sum(not row["prediction_reused"] for row in completed),
        "reused_calls": sum(row["prediction_reused"] for row in completed),
        "runtime_failures": sum(row["status"] != "completed" for row in completed), "raw_sha256": sha256_file(ORACLE_RAW),
    }


def lock_raw() -> dict:
    frozen = verify_frozen()
    if (OUTPUTS / "f13_oracle_openai_extracted.jsonl").exists():
        raise RuntimeError("Oracle extraction exists before raw lock")
    pages, rows = read_jsonl(ORACLE_INPUTS), read_jsonl(ORACLE_RAW)
    if len(rows) != 150 or [row["reader_input_identity"] for row in rows] != [row["reader_input_identity"] for row in pages]:
        raise RuntimeError("Cannot lock incomplete/misaligned Oracle raw records")
    allowed = {"completed", "ORACLE_RUNTIME_FAILURE"}
    if any(row["status"] not in allowed for row in rows):
        raise RuntimeError("Unknown Oracle raw status")
    audit = read_json(OUTPUTS / "f13_oracle_reuse_audit.json")
    audit.update({
        "status": "ORACLE_RAW_GENERATION_COMPLETE", "unique_oracle_reader_calls": sum(not row["prediction_reused"] for row in rows),
        "reuse_from_C3": sum(row["prediction_reuse_source"] == "C3" for row in rows),
        "reuse_from_C5": sum(row["prediction_reuse_source"] == "C5" for row in rows),
        "reuse_from_S3": sum(row["prediction_reuse_source"] == "S3" for row in rows),
        "all_reuse_identity_verified": all(not row["prediction_reused"] or row["reader_input_identity"] == next(page["reader_input_identity"] for page in pages if page["sample_id"] == row["sample_id"]) for row in rows),
    })
    write_json(OUTPUTS / "f13_oracle_reuse_audit.json", audit)
    lock = {
        "schema_version": 1, "status": "F13_ORACLE_RAW_LOCKED_BEFORE_GPT", "created_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_sha256": frozen["protocol_sha256"], "population_sha256": frozen["population_sha256"],
        "f12_main_lock_sha256": frozen["f12_main_lock_sha256"], "oracle_inputs_sha256": sha256_file(ORACLE_INPUTS),
        "oracle_raw_sha256": sha256_file(ORACLE_RAW), "reader_prompt_sha256": config()["reader"]["reader_prompt_sha256"],
        "reader_config_sha256": config()["reader"]["reader_config_sha256"], "git_commit_before_raw_lock": git("rev-parse", "HEAD"),
        "rows": 150, "completed": sum(row["status"] == "completed" for row in rows),
        "runtime_failures": sum(row["status"] != "completed" for row in rows),
        "unique_reader_calls": sum(not row["prediction_reused"] for row in rows), "reused_calls": sum(row["prediction_reused"] for row in rows),
        "evaluator_loaded_during_generation": False,
    }
    write_json(OUTPUTS / "F13_ORACLE_RAW_LOCK.json", lock)
    return lock

