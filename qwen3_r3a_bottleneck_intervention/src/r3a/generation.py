from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from .config import (
    ARM_B_AMENDMENT, FEASIBILITY, PREREG, R1_MODEL_VERIFICATION, R2_MANIFEST, REASONING_EVIDENCE,
    REASONING_RAW, REASONING_RAW_LOCK, ROI_RAW, ROI_RAW_LOCK, SELECTED, WORKSPACE,
)
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file
from .prompts import arm_a_messages, evidence_messages, synthesis_messages
from .provenance import git, verify_r2
from .reader import R3AReader


def _require_prereg_committed() -> str:
    relative = PREREG.relative_to(WORKSPACE).as_posix()
    commits = git("log", "--format=%H", "--", relative)
    if not commits:
        raise RuntimeError("R3A preregistration must be committed before scientific inference")
    return commits.splitlines()[0]


def _load_reader(cfg: dict) -> R3AReader:
    verification = read_json(R1_MODEL_VERIFICATION)
    if verification["revision"] != cfg["model"]["revision"]:
        raise RuntimeError("Qwen3 snapshot verification revision drift")
    return R3AReader(cfg, verification["snapshot_path"])


def _open(paths: list[str]) -> list[Image.Image]:
    return [Image.open(Path(path)).convert("RGB") for path in paths]


def generate_roi() -> dict:
    verify_r2()
    prereg_commit = _require_prereg_committed()
    if ROI_RAW_LOCK.exists():
        raise RuntimeError("Arm A raw lock exists; generation closed")
    cfg = read_json(PREREG)
    feasibility = read_json(FEASIBILITY)
    if feasibility["status"] != "PASS_1_3_4_5_6_FULL_PLUS_2_ROI":
        raise RuntimeError("Arm A feasibility did not pass")
    manifest = read_jsonl(R2_MANIFEST)
    selected = read_jsonl(SELECTED)
    if len(selected) != 150 or [r["sample_id"] for r in selected] != [r["sample_id"] for r in manifest]:
        raise RuntimeError("Arm A selected-region alignment mismatch")
    existing = read_jsonl(ROI_RAW)
    if len(existing) > 150:
        raise RuntimeError("Arm A checkpoint too long")
    reader = None
    for source, selection in zip(manifest[len(existing):], selected[len(existing):]):
        roi = selection["selected_regions"]
        identity = canonical_sha({"sample_id": source["sample_id"], "full_sha": source["png_sha256"], "roi_sha": [row["crop_sha256"] for row in roi], "prompt": cfg["arm_a"]["input"]["prompt_sha256"], "config": cfg["scientific_config_sha256"]})
        full_images, roi_images = _open(source["png_paths"]), _open([row["crop_path"] for row in roi])
        base = {
            "sample_id": source["sample_id"], "doc_id": source["doc_id"], "question": source["question"],
            "question_hash": source["question_hash"], "gold_page_idx": source["gold_page_idx"],
            "gold_page_count": source["gold_page_count"], "full_page_paths": source["png_paths"],
            "full_page_sha256": source["png_sha256"], "selected_regions": roi,
            "input_identity_sha256": identity, "preregistration_commit": prereg_commit,
            "reader_model": cfg["model"]["repository"], "model_revision": cfg["model"]["revision"],
            "prompt_sha256": cfg["arm_a"]["input"]["prompt_sha256"], "qwen_calls": 1,
        }
        try:
            if reader is None:
                reader = _load_reader(cfg)
            prediction, telemetry = reader.generate(arm_a_messages(source["question"], full_images, roi_images, roi), max_new_tokens=64)
            row = {**base, "raw_prediction": prediction, **telemetry, "status": "completed", "error": None, "oom": False, "cpu_offload": reader.cpu_offload, "device_map": reader.hf_device_map, "model_load_telemetry": reader.load_telemetry}
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {**base, "raw_prediction": "", "status": "failed", "error": message, "oom": "out of memory" in message.lower(), "cpu_offload": getattr(reader, "cpu_offload", None), "device_map": getattr(reader, "hf_device_map", None)}
        finally:
            for image in full_images + roi_images:
                image.close()
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({k: row[k] for k in ("sample_id", "input_identity_sha256", "raw_prediction", "status")})
        append_jsonl(ROI_RAW, row)
        count = len(existing) + 1
        existing.append(row)
        if count % 10 == 0 or count == 150 or row["status"] != "completed":
            print({"arm": "A", "completed": count, "total": 150, "status": row["status"]}, flush=True)
        if row["status"] != "completed":
            raise RuntimeError(f"Arm A failed closed at {row['sample_id']}: {row['error']}")
    return {"status": "COMPLETE", "rows": len(existing), "raw_sha256": sha256_file(ROI_RAW)}


def _parse_evidence(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    match = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not match:
        raise ValueError("No JSON object in evidence output")
    value = json.loads(match.group(0))
    if not isinstance(value, dict) or not isinstance(value.get("relevant"), bool) or not isinstance(value.get("evidence"), list) or any(not isinstance(item, str) or not item.strip() for item in value["evidence"]):
        raise ValueError("Evidence JSON schema mismatch")
    return {"relevant": value["relevant"], "evidence": [item.strip() for item in value["evidence"]]}


def generate_reasoning() -> dict:
    verify_r2()
    prereg_commit = _require_prereg_committed()
    if REASONING_RAW_LOCK.exists():
        raise RuntimeError("Arm B raw lock exists; generation closed")
    cfg = read_json(PREREG)
    if not ARM_B_AMENDMENT.is_file():
        raise RuntimeError("Arm B amendment is required after the reviewed 96-token truncation failure")
    amendment = read_json(ARM_B_AMENDMENT)
    if amendment.get("status") != "USER_AUTHORIZED_FINAL_TECHNICAL_BUDGET_AMENDMENT" or amendment.get("semantic_prompt_changed") is not False:
        raise RuntimeError("Arm B amendment status is invalid")
    if amendment.get("prompt_sha256") != cfg["arm_b"]["page_extraction"]["prompt_sha256"]:
        raise RuntimeError("Arm B amendment changed the frozen semantic prompt")
    evidence_max_new_tokens = int(amendment["amended_max_new_tokens"])
    if evidence_max_new_tokens != 768:
        raise RuntimeError("Unexpected amended Arm B evidence budget")
    amendment_sha = sha256_file(ARM_B_AMENDMENT)
    manifest = read_jsonl(R2_MANIFEST)
    expected_pages = [(row, page_idx, path, digest) for row in manifest for page_idx, path, digest in zip(row["gold_page_idx"], row["png_paths"], row["png_sha256"])]
    evidence_rows = read_jsonl(REASONING_EVIDENCE)
    if len(evidence_rows) > len(expected_pages):
        raise RuntimeError("Arm B evidence checkpoint too long")
    reader = None
    for source, page_idx, path, digest in expected_pages[len(evidence_rows):]:
        identity = canonical_sha({"sample_id": source["sample_id"], "page_idx": page_idx, "page_sha256": digest, "question_hash": source["question_hash"], "prompt": cfg["arm_b"]["page_extraction"]["prompt_sha256"], "config": cfg["scientific_config_sha256"], "arm_b_amendment_sha256": amendment_sha})
        image = Image.open(Path(path)).convert("RGB")
        base = {"sample_id": source["sample_id"], "doc_id": source["doc_id"], "question": source["question"], "question_hash": source["question_hash"], "page_idx": page_idx, "page_path": path, "page_sha256": digest, "evidence_input_identity_sha256": identity, "prompt_sha256": cfg["arm_b"]["page_extraction"]["prompt_sha256"], "max_new_tokens": evidence_max_new_tokens, "arm_b_amendment_sha256": amendment_sha, "preregistration_commit": prereg_commit}
        try:
            if reader is None:
                reader = _load_reader(cfg)
            raw, telemetry = reader.generate(evidence_messages(source["question"], page_idx, image), max_new_tokens=evidence_max_new_tokens)
            parsed = _parse_evidence(raw)
            row = {**base, "raw_evidence_output": raw, "evidence_record": parsed, **telemetry, "status": "completed", "error": None, "oom": False, "cpu_offload": reader.cpu_offload, "device_map": reader.hf_device_map, "model_load_telemetry": reader.load_telemetry}
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {**base, "raw_evidence_output": locals().get("raw", ""), "evidence_record": None, "status": "failed", "error": message, "oom": "out of memory" in message.lower()}
        finally:
            image.close()
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({k: row[k] for k in ("sample_id", "page_idx", "evidence_input_identity_sha256", "raw_evidence_output", "status")})
        append_jsonl(REASONING_EVIDENCE, row)
        evidence_rows.append(row)
        if len(evidence_rows) % 20 == 0 or len(evidence_rows) == len(expected_pages) or row["status"] != "completed":
            print({"arm": "B-evidence", "completed": len(evidence_rows), "total": len(expected_pages), "status": row["status"]}, flush=True)
        if row["status"] != "completed":
            raise RuntimeError(f"Arm B evidence failed closed at {row['sample_id']}/{page_idx}: {row['error']}")
    by_sample: dict[str, list[dict]] = {}
    for row in evidence_rows:
        by_sample.setdefault(row["sample_id"], []).append(row)
    raw_rows = read_jsonl(REASONING_RAW)
    if len(raw_rows) > 150:
        raise RuntimeError("Arm B synthesis checkpoint too long")
    for source in manifest[len(raw_rows):]:
        records = by_sample[source["sample_id"]]
        compact = [{"page_idx": row["page_idx"], **row["evidence_record"]} for row in records]
        compact_text = json.dumps(compact, ensure_ascii=False, separators=(",", ":"))
        identity = canonical_sha({"sample_id": source["sample_id"], "evidence_rows": [row["raw_row_identity"] for row in records], "prompt": cfg["arm_b"]["synthesis"]["prompt_sha256"], "config": cfg["scientific_config_sha256"], "arm_b_amendment_sha256": amendment_sha})
        base = {"sample_id": source["sample_id"], "doc_id": source["doc_id"], "question": source["question"], "question_hash": source["question_hash"], "gold_page_idx": source["gold_page_idx"], "gold_page_count": source["gold_page_count"], "evidence_records": compact, "evidence_row_identities": [row["raw_row_identity"] for row in records], "input_identity_sha256": identity, "prompt_sha256": cfg["arm_b"]["synthesis"]["prompt_sha256"], "arm_b_amendment_sha256": amendment_sha, "preregistration_commit": prereg_commit, "page_extraction_calls": len(records), "synthesis_calls": 1, "qwen_calls": len(records) + 1}
        try:
            if reader is None:
                reader = _load_reader(cfg)
            prediction, telemetry = reader.generate(synthesis_messages(source["question"], compact_text), max_new_tokens=64)
            extraction_latency = sum(float(row["latency_ms"]) for row in records)
            row = {**base, "raw_prediction": prediction, **telemetry, "synthesis_latency_ms": telemetry["latency_ms"], "page_extraction_latency_ms": extraction_latency, "total_latency_ms": extraction_latency + telemetry["latency_ms"], "page_extraction_peak_cuda_allocated_mb": max(float(r["cuda_allocated_mb"]) for r in records), "page_extraction_peak_cuda_reserved_mb": max(float(r["cuda_reserved_mb"]) for r in records), "page_extraction_peak_cpu_ram_mb": max(float(r["cpu_peak_rss_mb"]) for r in records), "status": "completed", "error": None, "oom": False, "cpu_offload": reader.cpu_offload, "device_map": reader.hf_device_map, "model_load_telemetry": reader.load_telemetry}
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            row = {**base, "raw_prediction": "", "status": "failed", "error": message, "oom": "out of memory" in message.lower()}
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        row["raw_row_identity"] = canonical_sha({k: row[k] for k in ("sample_id", "input_identity_sha256", "raw_prediction", "status")})
        append_jsonl(REASONING_RAW, row)
        raw_rows.append(row)
        if len(raw_rows) % 10 == 0 or len(raw_rows) == 150 or row["status"] != "completed":
            print({"arm": "B-synthesis", "completed": len(raw_rows), "total": 150, "status": row["status"]}, flush=True)
        if row["status"] != "completed":
            raise RuntimeError(f"Arm B synthesis failed closed at {row['sample_id']}: {row['error']}")
    return {"status": "COMPLETE", "evidence_rows": len(evidence_rows), "prediction_rows": len(raw_rows), "evidence_sha256": sha256_file(REASONING_EVIDENCE), "raw_sha256": sha256_file(REASONING_RAW)}
