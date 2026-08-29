from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

from .config import OUTPUTS, R1_MODEL_VERIFICATION, R1_PREREGISTERED, R21_PREREGISTERED, WORKSPACE
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file
from .provenance import git, verify_provenance


MANIFEST = OUTPUTS / "qwen3_oracle_input_manifest.jsonl"
FEASIBILITY = OUTPUTS / "qwen3_oracle_feasibility.json"
RAW = OUTPUTS / "qwen3_oracle_raw_predictions.jsonl"
RAW_LOCK = OUTPUTS / "QWEN3_ORACLE_RAW_LOCK.json"


def _require_committed(path: Path, label: str) -> str:
    relative = path.relative_to(WORKSPACE).as_posix()
    commits = git("log", "--format=%H", "--", relative)
    if not commits:
        raise RuntimeError(f"{label} must be committed before Oracle generation")
    return commits.splitlines()[0]


def _verify_preflight() -> tuple[dict, dict, list[dict], str]:
    verify_provenance()
    prereg_commit = _require_committed(R21_PREREGISTERED, "R2.1 preregistration")
    prereg = read_json(R21_PREREGISTERED)
    feasibility = read_json(FEASIBILITY)
    if feasibility["status"] != "PASS_1_TO_6_PAGES":
        raise RuntimeError("Exact 1-6 page feasibility gate did not pass")
    if sha256_file(FEASIBILITY) != prereg["stage_gates"]["feasibility_sha256"]:
        raise RuntimeError("Feasibility artifact changed after preregistration")
    if sha256_file(OUTPUTS / "R2_0_ANALYSIS_LOCK.json") != prereg["stage_gates"]["r2_0_lock_sha256"]:
        raise RuntimeError("R2.0 lock changed after preregistration")
    if sha256_file(MANIFEST) != prereg["gold_inputs"]["manifest_sha256"]:
        raise RuntimeError("Gold-page manifest changed after preregistration")
    r1_cfg = read_json(R1_PREREGISTERED)
    if r1_cfg["model"]["revision"] != prereg["model"]["revision"]:
        raise RuntimeError("Qwen3 revision differs from R1")
    frozen_reader = {key: prereg["reader"][key] for key in r1_cfg["reader"]}
    if r1_cfg["quantization"] != prereg["quantization"] or r1_cfg["reader"] != frozen_reader:
        raise RuntimeError("Reader configuration differs from R1")
    if r1_cfg["prompt"]["semantic_prompt_sha256"] != prereg["prompt"]["semantic_prompt_sha256"]:
        raise RuntimeError("Semantic prompt differs from R1")
    r1_source = str(WORKSPACE / "qwen3_reader_upgrade" / "src")
    if r1_source not in sys.path:
        sys.path.insert(0, r1_source)
    from r1.prompt_protocol import prompt_hash
    if prompt_hash() != prereg["prompt"]["semantic_prompt_sha256"]:
        raise RuntimeError("Exact R1 semantic prompt plumbing drift")
    manifest = read_jsonl(MANIFEST)
    if len(manifest) != 150 or len({row["sample_id"] for row in manifest}) != 150:
        raise RuntimeError("Oracle manifest is incomplete")
    for row in manifest:
        if len(row["gold_page_idx"]) != row["gold_page_count"] or len(row["png_paths"]) != row["gold_page_count"]:
            raise RuntimeError(f"Gold page cardinality mismatch: {row['sample_id']}")
        if any(row[key] for key in ("global_page_offset", "padding", "truncation", "filler_pages", "invented_duplicates", "reranking")):
            raise RuntimeError(f"Prohibited Oracle input mutation: {row['sample_id']}")
        for path_text, expected in zip(row["png_paths"], row["png_sha256"]):
            if sha256_file(Path(path_text)) != expected:
                raise RuntimeError(f"Oracle PNG drift: {path_text}")
    return prereg, r1_cfg, manifest, prereg_commit


def _row_base(page: dict, prereg: dict) -> dict:
    return {
        "sample_id": page["sample_id"],
        "doc_id": page["doc_id"],
        "gold_page_idx": page["gold_page_idx"],
        "gold_page_count": page["gold_page_count"],
        "png_paths": page["png_paths"],
        "png_sha256": page["png_sha256"],
        "input_identity_sha256": page["input_identity_sha256"],
        "question": page["question"],
        "question_hash": page["question_hash"],
        "reader_model": prereg["model"]["repository"],
        "model_revision": prereg["model"]["revision"],
        "reader_config_hash": prereg["model"]["r1_scientific_config_sha256"],
        "prompt_hash": prereg["prompt"]["semantic_prompt_sha256"],
        "quantization": prereg["quantization"],
        "processor": prereg["reader"]["processor"],
        "attention_backend": prereg["reader"]["attn_implementation"],
        "max_new_tokens": prereg["reader"]["max_new_tokens"],
        "do_sample": prereg["reader"]["do_sample"],
        "raw_prediction": "",
        "generated_token_count": 0,
        "latency_ms": 0.0,
        "cuda_allocated_mb": 0.0,
        "cuda_reserved_mb": 0.0,
        "cpu_ram_mb": 0.0,
        "status": "pending",
        "error": None,
        "oom": False,
    }


def generate_oracle() -> dict:
    if RAW_LOCK.exists():
        raise RuntimeError("Raw lock exists; Oracle generation is permanently closed")
    prereg, r1_cfg, manifest, prereg_commit = _verify_preflight()
    existing = read_jsonl(RAW)
    if len(existing) > 150:
        raise RuntimeError("Raw checkpoint has too many rows")
    for old, page in zip(existing, manifest):
        expected = _row_base(page, prereg)
        if old["sample_id"] != expected["sample_id"] or old["input_identity_sha256"] != expected["input_identity_sha256"]:
            raise RuntimeError("Raw checkpoint identity mismatch")
        if old["status"] != "completed" or old.get("error") is not None:
            raise RuntimeError("Failed/incomplete row persisted; STOP for review")
    run_id = datetime.now(timezone.utc).isoformat()
    append_jsonl(OUTPUTS / "qwen3_oracle_generation_runs.jsonl", {
        "run_id": run_id,
        "event": "started",
        "existing_valid_rows": len(existing),
        "preregistration_commit": prereg_commit,
    })
    r1_source = str(WORKSPACE / "qwen3_reader_upgrade" / "src")
    if r1_source not in sys.path:
        sys.path.insert(0, r1_source)
    from r1.reader import Qwen3Reader
    verification = read_json(R1_MODEL_VERIFICATION)
    reader = None
    completed = list(existing)
    for page in manifest[len(existing):]:
        base = _row_base(page, prereg)
        try:
            if reader is None:
                reader = Qwen3Reader(r1_cfg, verification["snapshot_path"])
            prediction, telemetry = reader.answer(page["question"], page["png_paths"])
            row = {
                **base,
                "raw_prediction": prediction,
                "generated_token_count": telemetry["generation_tokens"],
                "latency_ms": telemetry["latency_ms"],
                "cuda_allocated_mb": telemetry["cuda_telemetry"]["max_allocated_mb"],
                "cuda_reserved_mb": telemetry["cuda_telemetry"]["max_reserved_mb"],
                "cpu_ram_mb": telemetry["cpu_peak_rss_mb"],
                "input_dimensions": telemetry["input_dimensions"],
                "image_grid_thw": telemetry["image_grid_thw"],
                "estimated_visual_tokens_per_page": telemetry["estimated_visual_tokens_per_page"],
                "estimated_visual_tokens_total": telemetry["estimated_visual_tokens_total"],
                "device_map": reader.hf_device_map,
                "parameter_devices": reader.parameter_devices,
                "cpu_offload": reader.cpu_offload,
                "reader_environment": reader.environment,
                "model_load_telemetry": reader.load_telemetry,
                "status": "completed",
            }
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {
                **base,
                "status": "failed",
                "error": message,
                "oom": "out of memory" in message.lower(),
                "device_map": getattr(reader, "hf_device_map", None),
                "parameter_devices": getattr(reader, "parameter_devices", None),
                "cpu_offload": getattr(reader, "cpu_offload", None),
                "reader_environment": getattr(reader, "environment", None),
                "model_load_telemetry": getattr(reader, "load_telemetry", None),
            }
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({key: row[key] for key in ("sample_id", "input_identity_sha256", "raw_prediction", "status")})
        append_jsonl(RAW, row)
        completed.append(row)
        if len(completed) % 10 == 0 or len(completed) == 150 or row["status"] != "completed":
            print({"completed": len(completed), "total": 150, "status": row["status"]}, flush=True)
        if row["status"] != "completed":
            append_jsonl(OUTPUTS / "qwen3_oracle_generation_runs.jsonl", {"run_id": run_id, "event": "failed", "sample_id": row["sample_id"], "error": row["error"]})
            raise RuntimeError(f"Oracle generation failed closed at {row['sample_id']}: {row['error']}")
    if len(completed) != 150 or any(row["status"] != "completed" for row in completed):
        raise RuntimeError("Oracle generation incomplete")
    append_jsonl(OUTPUTS / "qwen3_oracle_generation_runs.jsonl", {"run_id": run_id, "event": "completed", "logical_rows": 150})
    return {"status": "COMPLETE", "logical_rows": 150, "raw_sha256": sha256_file(RAW)}
