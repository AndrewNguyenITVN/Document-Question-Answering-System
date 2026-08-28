from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import C3_PAGES, C4_PAGES, FEASIBILITY, MODEL_VERIFICATION, OUTPUTS, PREREGISTERED, raw_lock_path, raw_path, preregistered
from .frozen import git, verify_frozen
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file, write_json
from .prompt_protocol import prompt_hash
from .reader import Qwen3Reader


def _page_path(system: str):
    return C3_PAGES if system == "C3" else C4_PAGES


def _require_committed_preregistration() -> None:
    rel = str(PREREGISTERED.relative_to(PREREGISTERED.parent.parent)).replace("\\", "/")
    if not git("log", "--format=%H", "--", rel):
        raise RuntimeError("R1 preregistration must be committed before final150 generation")


def _row_base(page: dict, system: str, cfg: dict) -> dict:
    identity = canonical_sha({
        "sample_id": page["sample_id"],
        "question": page["question"],
        "ordered_pages": page["ordered_pages"],
        "ordered_png_sha256": page["page_image_sha256"],
        "model_revision": cfg["model"]["revision"],
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "semantic_prompt_sha256": cfg["prompt"]["semantic_prompt_sha256"],
    })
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
        "reader_input_identity": identity,
        "reader_model": cfg["model"]["repository"],
        "reader_revision": cfg["model"]["revision"],
        "reader_config_hash": cfg["scientific_config_sha256"],
        "reader_prompt_hash": cfg["prompt"]["semantic_prompt_sha256"],
        "quantization": cfg["quantization"],
        "processor": cfg["reader"]["processor"],
        "attention_backend": cfg["reader"]["attn_implementation"],
        "max_new_tokens": cfg["reader"]["max_new_tokens"],
        "do_sample": cfg["reader"]["do_sample"],
        "raw_prediction": "",
        "generation_tokens": 0,
        "latency_ms": 0.0,
        "cpu_peak_rss_mb": 0.0,
        "cuda_telemetry": {"max_allocated_mb": 0.0, "max_reserved_mb": 0.0},
        "status": "pending",
        "error": None,
        "oom": False,
    }


def generate(system: str) -> dict:
    system = system.upper()
    if system not in ("C3", "C4"):
        raise ValueError(system)
    verify_frozen()
    _require_committed_preregistration()
    cfg = preregistered()
    if prompt_hash() != cfg["prompt"]["semantic_prompt_sha256"]:
        raise RuntimeError("Reader semantic prompt drift")
    feasibility = read_json(FEASIBILITY)
    if system == "C4" and feasibility["cases"].get("C4", {}).get("status") != "PASS":
        raise RuntimeError("C4 is hardware-infeasible under the preregistered gate")
    page_path = _page_path(system)
    expected_hash = cfg["frozen_inputs"][f"{system.lower()}_pages_sha256"]
    if sha256_file(page_path) != expected_hash:
        raise RuntimeError(f"Frozen {system} page artifact drift")
    pages = read_jsonl(page_path)
    output = raw_path(system)
    existing = read_jsonl(output)
    if len(existing) > 150:
        raise RuntimeError("Raw checkpoint has too many rows")
    for old, page in zip(existing, pages):
        expected = _row_base(page, system, cfg)
        if old["sample_id"] != page["sample_id"] or old["reader_input_identity"] != expected["reader_input_identity"]:
            raise RuntimeError("Raw checkpoint identity mismatch")
        if old["status"] != "completed":
            raise RuntimeError("Failed row persisted; scientific rerun requires explicit review")
    run_id = datetime.now(timezone.utc).isoformat()
    append_jsonl(OUTPUTS / "qwen3_generation_runs.jsonl", {"run_id": run_id, "system": system, "event": "started", "existing_rows": len(existing)})
    reader = None
    completed = list(existing)
    model_verification = read_json(MODEL_VERIFICATION)
    for page in pages[len(existing):]:
        base = _row_base(page, system, cfg)
        try:
            if reader is None:
                reader = Qwen3Reader(cfg, model_verification["snapshot_path"])
            prediction, telemetry = reader.answer(page["question"], page["ordered_png_paths"])
            row = {**base, **telemetry, "raw_prediction": prediction, "status": "completed", "reader_environment": reader.environment, "model_load_telemetry": reader.load_telemetry}
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {**base, "status": "failed", "error": message, "oom": "out of memory" in message.lower(), "reader_environment": getattr(reader, "environment", None), "model_load_telemetry": getattr(reader, "load_telemetry", None)}
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({key: row[key] for key in ("sample_id", "system", "reader_input_identity", "raw_prediction", "status")})
        append_jsonl(output, row)
        completed.append(row)
        if len(completed) % 50 == 0 or len(completed) == 150 or row["status"] != "completed":
            print(json.dumps({"system": system, "completed": len(completed), "status": row["status"]}), flush=True)
        if row["status"] != "completed":
            raise RuntimeError(f"{system} generation failed closed at {row['sample_id']}: {row['error']}")
    if len(completed) != 150 or any(row["status"] != "completed" for row in completed):
        raise RuntimeError(f"{system} generation incomplete")
    append_jsonl(OUTPUTS / "qwen3_generation_runs.jsonl", {"run_id": run_id, "system": system, "event": "completed", "rows": 150})
    return {"system": system, "logical_predictions": 150, "raw_sha256": sha256_file(output)}


def lock_raw(system: str) -> dict:
    system = system.upper()
    verify_frozen()
    _require_committed_preregistration()
    if raw_lock_path(system).exists():
        raise RuntimeError(f"{system} raw lock already exists")
    cfg = preregistered()
    feasibility = read_json(FEASIBILITY)
    if system == "C4" and feasibility["cases"].get("C4", {}).get("status") != "PASS":
        lock = {
            "schema_version": 1,
            "status": "HARDWARE_INFEASIBLE_FROM_PREREGISTERED_GATE",
            "system": "C4",
            "logical_predictions": 0,
            "feasibility_sha256": sha256_file(FEASIBILITY),
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "created_utc": datetime.now(timezone.utc).isoformat(),
        }
        write_json(raw_lock_path(system), lock)
        return lock
    rows = read_jsonl(raw_path(system))
    if len(rows) != 150 or any(row["status"] != "completed" for row in rows):
        raise RuntimeError(f"Cannot lock incomplete {system} raw predictions")
    pages = read_jsonl(_page_path(system))
    if [r["sample_id"] for r in rows] != [p["sample_id"] for p in pages]:
        raise RuntimeError("Raw prediction order mismatch")
    lock = {
        "schema_version": 1,
        "status": "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION",
        "system": system,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "logical_predictions": 150,
        "raw_sha256": sha256_file(raw_path(system)),
        "page_inputs_sha256": sha256_file(_page_path(system)),
        "preregistration_sha256": sha256_file(PREREGISTERED),
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "gold_or_evaluator_loaded_during_generation": False,
        "git_commit_before_lock": git("rev-parse", "HEAD"),
    }
    write_json(raw_lock_path(system), lock)
    return lock

