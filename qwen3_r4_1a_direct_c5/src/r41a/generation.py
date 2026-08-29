from __future__ import annotations

import gc
import re
import sys
from datetime import datetime, timezone

from .config import C5_INPUTS, PREREGISTERED, PROJECT, QWEN_SNAPSHOT, R1, RAW, RAW_LOCK, ROOT, preregistered
from .io_utils import append_jsonl, canonical_sha, now_utc, read_jsonl, sha256_file, write_json
from .verify import git, verify_c5


def _require_committed_preregistration() -> str:
    rel = PREREGISTERED.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", rel)
    if not commit:
        raise RuntimeError("R4.1A preregistration must be committed before final150 generation")
    return commit


def _repetition(text: str) -> bool:
    tokens = re.findall(r"\w+|[^\w\s]", text.lower())
    for size in range(3, 13):
        for start in range(0, len(tokens) - 3 * size + 1):
            phrase = tokens[start : start + size]
            if phrase == tokens[start + size : start + 2 * size] == tokens[start + 2 * size : start + 3 * size]:
                return True
    return False


def _row_base(page: dict, cfg: dict) -> dict:
    identity = canonical_sha(
        {
            "sample_id": page["sample_id"],
            "question": page["question"],
            "ordered_pages": page["ordered_pages"],
            "ordered_png_sha256": page["page_image_sha256"],
            "model_revision": cfg["model"]["revision"],
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "semantic_prompt_sha256": cfg["prompt"]["semantic_prompt_sha256"],
        }
    )
    return {
        "sample_id": page["sample_id"],
        "doc_id": page["doc_id"],
        "system": "DIRECT_C5",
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
        "qwen_calls": 1,
        "raw_prediction": "",
        "generation_tokens": 0,
        "latency_ms": 0.0,
        "cpu_peak_rss_mb": 0.0,
        "cuda_telemetry": {"max_allocated_mb": 0.0, "max_reserved_mb": 0.0},
        "status": "pending",
        "error": None,
        "oom": False,
        "token_ceiling_hit": False,
        "blank_output": False,
        "repetition_anomaly": False,
    }


def generate() -> dict:
    prereg_commit = _require_committed_preregistration()
    verification = verify_c5()
    cfg = preregistered()
    if verification["artifact_sha256"] != cfg["candidate"]["c5_input_sha256"]:
        raise RuntimeError("C5 verification/preregistration mismatch")
    r1_src = str(R1 / "src")
    if r1_src not in sys.path:
        sys.path.insert(0, r1_src)
    from r1.prompt_protocol import prompt_hash
    from r1.reader import Qwen3Reader

    if prompt_hash() != cfg["prompt"]["semantic_prompt_sha256"]:
        raise RuntimeError("frozen R1 semantic prompt drift")
    pages = read_jsonl(C5_INPUTS)
    existing = read_jsonl(RAW)
    if len(existing) > 150:
        raise RuntimeError("raw checkpoint has too many rows")
    for prior, page in zip(existing, pages):
        expected = _row_base(page, cfg)
        if prior["sample_id"] != page["sample_id"] or prior["reader_input_identity"] != expected["reader_input_identity"]:
            raise RuntimeError("raw checkpoint identity mismatch")
        if prior["status"] != "completed":
            raise RuntimeError("failed scientific row persisted; no automatic retry allowed")
    reader = None
    completed = list(existing)
    for page in pages[len(existing) :]:
        base = _row_base(page, cfg)
        try:
            if reader is None:
                reader = Qwen3Reader(cfg, str(QWEN_SNAPSHOT))
            prediction, telemetry = reader.answer(page["question"], page["ordered_png_paths"])
            row = {
                **base,
                **telemetry,
                "raw_prediction": prediction,
                "status": "completed",
                "reader_environment": reader.environment,
                "model_load_telemetry": reader.load_telemetry,
                "token_ceiling_hit": telemetry["generation_tokens"] >= cfg["reader"]["max_new_tokens"],
                "blank_output": not bool(prediction.strip()),
                "repetition_anomaly": _repetition(prediction),
            }
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {
                **base,
                "status": "failed",
                "error": message,
                "oom": "out of memory" in message.lower(),
                "reader_environment": getattr(reader, "environment", None),
                "model_load_telemetry": getattr(reader, "load_telemetry", None),
            }
        row["completed_utc"] = now_utc()
        row["raw_row_identity"] = canonical_sha(
            {key: row[key] for key in ("sample_id", "system", "reader_input_identity", "raw_prediction", "status")}
        )
        append_jsonl(RAW, row)
        completed.append(row)
        if len(completed) % 10 == 0 or row["status"] != "completed":
            print(
                {
                    "completed": len(completed),
                    "status": row["status"],
                    "latency_ms": row.get("latency_ms"),
                    "tokens": row.get("generation_tokens"),
                },
                flush=True,
            )
        if row["status"] != "completed":
            raise RuntimeError(f"generation failed closed at {row['sample_id']}: {row['error']}")
    if len(completed) != 150 or len({row["sample_id"] for row in completed}) != 150:
        raise RuntimeError("R4.1A generation incomplete")
    if any(row["status"] != "completed" or row["qwen_calls"] != 1 for row in completed):
        raise RuntimeError("R4.1A row failure or call-count violation")
    del reader
    gc.collect()
    return {"rows": 150, "raw_sha256": sha256_file(RAW), "preregistration_commit": prereg_commit}


def lock_raw() -> dict:
    prereg_commit = _require_committed_preregistration()
    if RAW_LOCK.exists():
        raise RuntimeError("R4.1A raw lock already exists")
    cfg = preregistered()
    pages = read_jsonl(C5_INPUTS)
    rows = read_jsonl(RAW)
    if len(rows) != 150 or [row["sample_id"] for row in rows] != [row["sample_id"] for row in pages]:
        raise RuntimeError("cannot lock incomplete or misaligned raw predictions")
    if any(row["status"] != "completed" or row["qwen_calls"] != 1 for row in rows):
        raise RuntimeError("cannot lock failed raw predictions")
    lock = {
        "schema_version": 1,
        "status": "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION",
        "created_utc": now_utc(),
        "system": "DIRECT_C5",
        "logical_predictions": 150,
        "unique_samples": len({row["sample_id"] for row in rows}),
        "raw_sha256": sha256_file(RAW),
        "c5_input_sha256": sha256_file(C5_INPUTS),
        "preregistration_sha256": sha256_file(PREREGISTERED),
        "preregistration_commit": prereg_commit,
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "gold_or_evaluator_loaded_during_generation": False,
        "qwen_calls_per_query": 1,
        "git_commit_before_lock": git("rev-parse", "HEAD"),
    }
    write_json(RAW_LOCK, lock)
    return lock

