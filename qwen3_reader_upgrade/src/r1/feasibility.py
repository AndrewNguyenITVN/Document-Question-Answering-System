from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from PIL import Image, ImageDraw

from .config import FEASIBILITY, MODEL_VERIFICATION, OUTPUTS, technical
from .io_utils import read_json, sha256_file, write_json
from .reader import Qwen3Reader


def _smoke_image():
    path = OUTPUTS / "qwen3_feasibility_synthetic_page.png"
    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    draw.text((80, 80), "R1 TECHNICAL FEASIBILITY INPUT - NOT FINAL150", fill="black")
    for row in range(12):
        draw.text((80, 180 + row * 80), f"Synthetic row {row + 1}: value {100 + row}", fill="black")
    image.save(path)
    image.close()
    return path


def run() -> dict:
    verification = read_json(MODEL_VERIFICATION)
    cfg = technical()
    path = _smoke_image()
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "RUNNING",
        "input_scope": "synthetic non-evaluation input; no final150 question or score inspected",
        "input_path": str(path.resolve()),
        "input_sha256": sha256_file(path),
        "config": {"model_revision": cfg["model"]["revision"], "quantization": cfg["quantization"], "reader": cfg["reader"]},
        "load": None,
        "cases": {},
    }
    write_json(FEASIBILITY, result)
    try:
        reader = Qwen3Reader(cfg, verification["snapshot_path"])
        result["load"] = {"status": "PASS", **reader.load_telemetry, **reader.environment}
    except Exception as exc:
        result.update({"status": "MODEL_LOAD_FAILED", "error": f"{type(exc).__name__}: {exc}"})
        write_json(FEASIBILITY, result)
        raise
    question = "What value is shown in synthetic row 5?"
    for name, count in (("one_page", 1), ("C3", 3), ("C4", 4)):
        try:
            answer, telemetry = reader.answer(question, [str(path)] * count)
            result["cases"][name] = {"status": "PASS", "page_count": count, "prediction": answer, **telemetry}
        except RuntimeError as exc:
            oom = "out of memory" in str(exc).lower()
            result["cases"][name] = {"status": "OOM" if oom else "FAILED", "page_count": count, "error": f"{type(exc).__name__}: {exc}"}
            if name in ("one_page", "C3"):
                result["status"] = "C3_HARDWARE_INFEASIBLE" if name == "C3" else "TECHNICAL_INFEASIBLE"
                write_json(FEASIBILITY, result)
                return result
            break
        finally:
            write_json(FEASIBILITY, result)
    if result["cases"].get("C3", {}).get("status") == "PASS":
        result["status"] = "PASS_C3_C4" if result["cases"].get("C4", {}).get("status") == "PASS" else "PASS_C3_C4_HARDWARE_INFEASIBLE"
    write_json(FEASIBILITY, result)
    return result

