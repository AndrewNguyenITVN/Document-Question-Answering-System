from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import subprocess
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
SYNTHETIC = BASE / "synthetic"
HEAVY_ROOT = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env")
MODEL_CACHE = HEAVY_ROOT / "paddlex_cache"
TESSERACT = HEAVY_ROOT / "Tesseract-OCR" / "tesseract.exe"
TESSDATA = HEAVY_ROOT / "Tesseract-OCR" / "tessdata"
IMAGES = {
    "normal": SYNTHETIC / "synthetic_normal.png",
    "96_DPI_equivalent": SYNTHETIC / "synthetic_96dpi_equivalent_upscaled.png",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class NetworkBlock:
    def __init__(self) -> None:
        self.attempts: list[str] = []
        self.original_connect = socket.socket.connect
        self.original_create_connection = socket.create_connection

    def enable(self) -> None:
        owner = self

        def blocked_connect(sock: socket.socket, address: Any) -> None:
            owner.attempts.append(repr(address))
            raise OSError("OCR_ENV_OFFLINE_NETWORK_BLOCK")

        def blocked_create_connection(address: Any, *args: Any, **kwargs: Any) -> None:
            owner.attempts.append(repr(address))
            raise OSError("OCR_ENV_OFFLINE_NETWORK_BLOCK")

        socket.socket.connect = blocked_connect
        socket.create_connection = blocked_create_connection


def recursive_nonempty_text_count(value: Any) -> int:
    if isinstance(value, dict):
        count = 0
        for key, child in value.items():
            if key in {"rec_texts", "texts"} and isinstance(child, list):
                count += sum(isinstance(item, str) and bool(item.strip()) for item in child)
            else:
                count += recursive_nonempty_text_count(child)
        return count
    if isinstance(value, (list, tuple)):
        return sum(recursive_nonempty_text_count(item) for item in value)
    return 0


def paddle_result_payload(result: Any) -> Any:
    value = getattr(result, "json", None)
    if callable(value):
        value = value()
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return {"opaque_nonempty": bool(value)}
    if value is not None:
        return value
    return {"opaque_nonempty": bool(str(result))}


def run_paddle(mode: str, blocker: NetworkBlock) -> dict[str, Any]:
    os.environ["PADDLE_PDX_CACHE_HOME"] = str(MODEL_CACHE)
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True" if mode == "offline" else "False"
    os.environ["HF_HOME"] = str(HEAVY_ROOT / "hf_cache")
    os.environ["MODELSCOPE_CACHE"] = str(HEAVY_ROOT / "modelscope_cache")
    import paddle
    from paddleocr import PaddleOCR

    compiled = bool(paddle.device.is_compiled_with_cuda())
    gpu_count = int(paddle.device.cuda.device_count())
    if compiled and gpu_count:
        paddle.set_device("gpu:0")
        try:
            paddle.device.cuda.reset_max_memory_allocated(0)
            paddle.device.cuda.reset_max_memory_reserved(0)
        except Exception:
            pass
    load_start = time.perf_counter()
    engine = PaddleOCR(
        lang="en",
        ocr_version="PP-OCRv5",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        device="gpu:0",
    )
    load_seconds = time.perf_counter() - load_start
    rows = []
    for label, path in IMAGES.items():
        started = time.perf_counter()
        error = None
        results = []
        try:
            results = list(engine.predict(str(path)))
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
        elapsed = time.perf_counter() - started
        payloads = [paddle_result_payload(result) for result in results]
        nonempty_count = sum(recursive_nonempty_text_count(value) for value in payloads)
        rows.append({"image": label, "image_sha256": sha(path), "process_success": error is None, "nonempty_output": nonempty_count > 0, "recognized_segment_count": nonempty_count, "runtime_seconds": elapsed, "exception": error, "recognized_text_persisted": False})
    try:
        peak_allocated = int(paddle.device.cuda.max_memory_allocated(0)) if compiled and gpu_count else None
        peak_reserved = int(paddle.device.cuda.max_memory_reserved(0)) if compiled and gpu_count else None
    except Exception:
        peak_allocated = None
        peak_reserved = None
    return {"engine": "PaddleOCR", "versions": {"paddle": paddle.__version__}, "mode": mode, "model_load_seconds": load_seconds, "compiled_with_CUDA": compiled, "CUDA_device_count": gpu_count, "selected_device": paddle.get_device(), "GPU_name": paddle.device.cuda.get_device_name(0) if compiled and gpu_count else None, "peak_CUDA_allocated_bytes": peak_allocated, "peak_CUDA_reserved_bytes": peak_reserved, "calls": rows, "network_blocked_attempts": list(blocker.attempts), "quality_evaluation": False}


def run_tesseract(mode: str, blocker: NetworkBlock) -> dict[str, Any]:
    import pytesseract
    from PIL import Image
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT)
    os.environ["TESSDATA_PREFIX"] = str(TESSDATA)
    version = subprocess.check_output([str(TESSERACT), "--version"], text=True, encoding="utf-8", errors="replace").splitlines()[0].strip()
    rows = []
    for label, path in IMAGES.items():
        started = time.perf_counter()
        error = None
        output = ""
        try:
            output = pytesseract.image_to_string(Image.open(path), lang="eng", config="--oem 3 --psm 3")
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
        elapsed = time.perf_counter() - started
        rows.append({"image": label, "image_sha256": sha(path), "process_success": error is None, "nonempty_output": bool(output.strip()), "output_character_count": len(output.strip()), "runtime_seconds": elapsed, "exception": error, "recognized_text_persisted": False})
    return {"engine": "Tesseract", "versions": {"tesseract": version, "pytesseract": pytesseract.__version__}, "mode": mode, "model_load_seconds": None, "selected_device": "CPU", "language": "eng", "config": "--oem 3 --psm 3", "calls": rows, "network_blocked_attempts": list(blocker.attempts), "quality_evaluation": False}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["online", "offline"])
    args = parser.parse_args()
    blocker = NetworkBlock()
    if args.mode == "offline":
        blocker.enable()
    output = {"schema_version": 1, "status": "SYNTHETIC_EXECUTION_ONLY", "mode": args.mode, "network_socket_block_enabled": args.mode == "offline", "benchmark_input_count": 0, "quality_selection": False, "engines": []}
    for runner in [run_paddle, run_tesseract]:
        try:
            output["engines"].append(runner(args.mode, blocker))
        except Exception as exc:
            output["engines"].append({"engine": "PaddleOCR" if runner is run_paddle else "Tesseract", "mode": args.mode, "fatal_initialization_error": {"type": type(exc).__name__, "message": str(exc)}, "calls": [], "network_blocked_attempts": list(blocker.attempts), "quality_evaluation": False})
    path = OUT / f"hybrid_v2_text_p1e_ocr_env_smoke_{args.mode}.json"
    write_json(path, output)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
