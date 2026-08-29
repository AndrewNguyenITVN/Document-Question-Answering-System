from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from .config import CANDIDATES, FEASIBILITY, PREREG, R1_MODEL_VERIFICATION, R2_MANIFEST
from .io_utils import read_json, read_jsonl, sha256_file, write_json
from .prompts import arm_a_messages
from .provenance import verify_r2
from .reader import R3AReader


def run_feasibility() -> dict:
    verify_r2()
    cfg = read_json(PREREG)
    manifest = read_jsonl(R2_MANIFEST)
    candidates = {row["sample_id"]: row for row in read_jsonl(CANDIDATES)}
    verification = read_json(R1_MODEL_VERIFICATION)
    reader = R3AReader(cfg, verification["snapshot_path"])
    cases = []
    for page_count in (1, 3, 4, 5, 6):
        source = next(row for row in manifest if row["gold_page_count"] == page_count)
        roi = candidates[source["sample_id"]]["candidates"][:2]
        full_images = [Image.open(Path(path)).convert("RGB") for path in source["png_paths"]]
        roi_images = [Image.open(Path(row["crop_path"])).convert("RGB") for row in roi]
        try:
            _, telemetry = reader.generate(
                arm_a_messages("State whether the supplied page images are visible. Reply only OK.", full_images, roi_images, roi),
                max_new_tokens=64,
            )
            cases.append({
                "full_pages": page_count, "roi_images": 2, "status": "PASS", "oom": False,
                "cpu_offload": reader.cpu_offload, "device_map": reader.hf_device_map, **telemetry,
            })
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            cases.append({"full_pages": page_count, "roi_images": 2, "status": "FAIL", "oom": "out of memory" in message.lower(), "error": message, "cpu_offload": reader.cpu_offload, "device_map": reader.hf_device_map})
        finally:
            for image in full_images + roi_images:
                image.close()
        if cases[-1]["status"] != "PASS":
            break
        print({"feasibility": f"{page_count}+2", "status": cases[-1]["status"]}, flush=True)
    status = "PASS_1_3_4_5_6_FULL_PLUS_2_ROI" if len(cases) == 5 and all(row["status"] == "PASS" for row in cases) else "ARM_A_HARDWARE_INFEASIBLE"
    result = {
        "schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "status": status,
        "synthetic_question_no_gold_evaluation": True, "cases": cases,
        "preregistration_sha256": sha256_file(PREREG), "candidate_manifest_sha256": sha256_file(CANDIDATES),
        "model_load_telemetry": reader.load_telemetry, "reader_environment": reader.environment,
    }
    write_json(FEASIBILITY, result)
    if status != "PASS_1_3_4_5_6_FULL_PLUS_2_ROI":
        raise RuntimeError("ARM_A_HARDWARE_INFEASIBLE")
    return result

