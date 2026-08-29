from __future__ import annotations

import sys
from datetime import datetime, timezone

from PIL import Image, ImageDraw

from .config import OUTPUTS, R1_MODEL_VERIFICATION, R1_PREREGISTERED, WORKSPACE
from .io_utils import read_json, sha256_file, write_json
from .provenance import git, verify_provenance


def _synthetic_page():
    path = OUTPUTS / "qwen3_oracle_feasibility_synthetic_page.png"
    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    draw.text((80, 80), "R2.1 TECHNICAL FEASIBILITY - NOT FINAL150", fill="black")
    for row in range(16):
        draw.text((80, 180 + row * 72), f"Synthetic safe row {row + 1}: value {200 + row}", fill="black")
    image.save(path)
    image.close()
    return path


def _require_r20_committed() -> str:
    lock = OUTPUTS / "R2_0_ANALYSIS_LOCK.json"
    if not lock.is_file():
        raise RuntimeError("R2.0 lock is missing")
    relative = lock.relative_to(WORKSPACE).as_posix()
    commits = git("log", "--format=%H", "--", relative)
    if not commits:
        raise RuntimeError("R2.0 lock must be committed before feasibility")
    return commits.splitlines()[0]


def run_feasibility() -> dict:
    provenance = verify_provenance()
    r20_commit = _require_r20_committed()
    cfg = read_json(R1_PREREGISTERED)
    verification = read_json(R1_MODEL_VERIFICATION)
    if cfg["model"]["revision"] != verification["revision"]:
        raise RuntimeError("R1 model verification revision mismatch")
    r1_source = str(WORKSPACE / "qwen3_reader_upgrade" / "src")
    if r1_source not in sys.path:
        sys.path.insert(0, r1_source)
    from r1.reader import Qwen3Reader

    page = _synthetic_page()
    target = OUTPUTS / "qwen3_oracle_feasibility.json"
    result = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "RUNNING",
        "input_scope": "synthetic non-evaluation safe input; no final150 QA generation and no score inspection",
        "synthetic_page_path": str(page.resolve()),
        "synthetic_page_sha256": sha256_file(page),
        "r20_lock_commit": r20_commit,
        "r20_provenance_status": provenance["status"],
        "exact_r1_plumbing_imported": "qwen3_reader_upgrade/src/r1/reader.py and prompt_protocol.py",
        "config": {
            "repository": cfg["model"]["repository"],
            "revision": cfg["model"]["revision"],
            "quantization": cfg["quantization"],
            "reader": cfg["reader"],
            "semantic_prompt_sha256": cfg["prompt"]["semantic_prompt_sha256"],
        },
        "model_load": None,
        "device_map": None,
        "cpu_offload": None,
        "cases": {},
        "final150_scores_inspected": False,
    }
    write_json(target, result)
    try:
        reader = Qwen3Reader(cfg, verification["snapshot_path"])
        result["model_load"] = {"status": "PASS", **reader.load_telemetry}
        result["device_map"] = reader.hf_device_map
        result["parameter_devices"] = reader.parameter_devices
        result["cpu_offload"] = reader.cpu_offload
        result["environment"] = reader.environment
    except Exception as exc:
        result["status"] = "MODEL_LOAD_FAILED"
        result["error"] = f"{type(exc).__name__}: {exc}"
        write_json(target, result)
        return result

    question = "What value is shown in synthetic safe row 5?"
    for page_count in range(1, 7):
        try:
            prediction, telemetry = reader.answer(question, [str(page)] * page_count)
            result["cases"][str(page_count)] = {
                "status": "PASS",
                "page_count": page_count,
                "prediction": prediction,
                "latency_ms": telemetry["latency_ms"],
                "peak_cuda_allocated_mb": telemetry["cuda_telemetry"]["max_allocated_mb"],
                "peak_cuda_reserved_mb": telemetry["cuda_telemetry"]["max_reserved_mb"],
                "peak_cpu_rss_mb": telemetry["cpu_peak_rss_mb"],
                "generated_tokens": telemetry["generation_tokens"],
                "estimated_visual_tokens_total": telemetry["estimated_visual_tokens_total"],
                "input_dimensions": telemetry["input_dimensions"],
                "image_grid_thw": telemetry["image_grid_thw"],
                "device_map": reader.hf_device_map,
                "cpu_offload": reader.cpu_offload,
                "oom": False,
            }
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            oom = "out of memory" in message.lower()
            result["cases"][str(page_count)] = {
                "status": "OOM" if oom else "FAILED",
                "page_count": page_count,
                "error": message,
                "device_map": reader.hf_device_map,
                "cpu_offload": reader.cpu_offload,
                "oom": oom,
            }
            result["status"] = "HARDWARE_INFEASIBLE_UNDER_FROZEN_CONFIG" if oom else "FEASIBILITY_FAILED"
            result["stop_before_scientific_oracle"] = True
            write_json(target, result)
            return result
        finally:
            write_json(target, result)
    result["status"] = "PASS_1_TO_6_PAGES"
    result["stop_before_scientific_oracle"] = False
    result["oom"] = False
    write_json(target, result)
    return result

