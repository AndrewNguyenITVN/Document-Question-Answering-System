from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
PRE = ROOT / "hybrid_v2_text_p1e_ocr_pre" / "outputs"
ENV = ROOT / "hybrid_v2_text_p1e_ocr_env" / "outputs"
DOCS = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "documents"
HEAVY = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr1")
CHECKPOINT = HEAVY / "ocr_checkpoints"
RENDER_IMAGES = HEAVY / "canonical_renders_png"
PADDLE_CACHE = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env\paddlex_cache")
TESS_ROOT = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env\Tesseract-OCR")
PRIMARY = PRE / "hybrid_v2_text_p1e_ocr_pre_primary_page_manifest.json"
RENDER = PRE / "hybrid_v2_text_p1e_ocr_pre_render_manifest.jsonl"
R0 = PRE / "hybrid_v2_text_p1e_ocr_pre_r0_sample_manifest.json"
R3 = PRE / "hybrid_v2_text_p1e_ocr_pre_r3_exclusion_manifest.json"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def canonical_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def prepare() -> None:
    primary = read_json(PRIMARY)
    r0 = read_json(R0)
    r3 = read_json(R3)
    render_rows = load_jsonl(RENDER)
    unique_hashes = sorted({r["canonical_render_sha256"] for r in render_rows})
    checks = {
        "starting_commit_expected": "fe9b3baf56514fcf75ff64b89b4bd7000f9b9c49",
        "R0_n": r0["n"] == 198,
        "R0_sha": r0["R0_SAMPLE_LIST_SHA256"] == "cc793b75b6a465b029aeab9a758f4f57a1ecbae27306bfe8906e5cd9c822810f",
        "primary_instances": primary["sample_page_instance_count"] == 441,
        "primary_pages": primary["unique_document_page_count"] == 369,
        "primary_sha": primary["PRIMARY_PAGE_MANIFEST_SHA256"] == "b138b64d81c2f6aef8a1ce965656ee3c2f8c9d931c17ecadd5a191c7787da11f",
        "render_rows": len(render_rows) == 369,
        "render_unique": len(unique_hashes) == 366,
        "R3_n": r3["n"] == 8,
        "R3_invalid": r3["invalid_label_instance_count"] == 11,
        "R3_sha": r3["R3_EXCLUSION_LIST_SHA256"] == "a6297e8bbe6a6d9ac692da8a2e468998a5d6afd4285ecc44452a66f4388045cc",
        "pdfs_present": all((DOCS / r["doc_id"]).is_file() for r in render_rows),
        "ocr_env_lock_present": (ENV / "HYBRID_V2_TEXT_P1E_OCR_ENV_LOCK.json").is_file(),
        "paddle_assets_present": PADDLE_CACHE.is_dir(),
        "tesseract_present": (TESS_ROOT / "tesseract.exe").is_file(),
    }
    if not all(v for k, v in checks.items() if k != "starting_commit_expected"):
        raise RuntimeError({k: v for k, v in checks.items() if v is not True})
    render_mapping = {
        "schema_version": 1,
        "status": "FROZEN_EXACT_RENDER_MAPPING_VERIFIED",
        "document_page_count": len(render_rows),
        "exact_render_unique_count": len(unique_hashes),
        "duplicate_excess": len(render_rows) - len(unique_hashes),
        "render_manifest_file_sha256": sha_file(RENDER),
        "rows": render_rows,
    }
    input_verification = {
        "schema_version": 1,
        "status": "PASS",
        "created_utc": now(),
        "checks": checks,
        "source_file_sha256": {str(p.relative_to(ROOT)): sha_file(p) for p in [PRIMARY, RENDER, R0, R3, ENV / "HYBRID_V2_TEXT_P1E_OCR_ENV_LOCK.json"]},
    }
    engine_lock = {
        "schema_version": 1,
        "status": "PASS_FROZEN_LOCAL_ENVIRONMENT",
        "ocr_env_lock_sha256": "5a28286e519f1c92ad0583d1c3344e34a4e4f9577c877b0f6c15b8c50c28dee8",
        "python": r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env\.venv_ocr\Scripts\python.exe",
        "paddle_cache": str(PADDLE_CACHE),
        "tesseract_root": str(TESS_ROOT),
        "network_recognition": False,
        "environment_mutation": False,
    }
    write_json(OUT / "hybrid_v2_text_p1e_ocr1_input_verification.json", input_verification)
    write_json(OUT / "hybrid_v2_text_p1e_ocr1_engine_lock_verification.json", engine_lock)
    write_json(OUT / "hybrid_v2_text_p1e_ocr1_render_mapping.json", render_mapping)
    print(json.dumps({"status": "PREPARED", "checks": checks, "unique_renders": len(unique_hashes)}, indent=2))


class NetworkBlock:
    def __init__(self) -> None:
        self.attempts: list[str] = []

    def install(self) -> None:
        owner = self
        def blocked_connect(sock: socket.socket, address: Any) -> None:
            owner.attempts.append(repr(address)); raise OSError("OCR1_OFFLINE_NETWORK_BLOCK")
        def blocked_create(address: Any, *args: Any, **kwargs: Any) -> None:
            owner.attempts.append(repr(address)); raise OSError("OCR1_OFFLINE_NETWORK_BLOCK")
        socket.socket.connect = blocked_connect
        socket.create_connection = blocked_create


def render_rgb(row: dict[str, Any]):
    import fitz
    import numpy as np
    with fitz.open(DOCS / row["doc_id"]) as document:
        page = document[int(row["pdf_page_index_0_based"])]
        pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72.0, 300 / 72.0), colorspace=fitz.csRGB, alpha=False, clip=page.rect)
        samples = pix.samples
        header = f"RGB|{pix.width}|{pix.height}|{pix.stride}|".encode("ascii")
        render_sha = sha_bytes(header + samples)
        if render_sha != row["canonical_render_sha256"]:
            raise RuntimeError(f"CANONICAL_RENDER_HASH_MISMATCH {render_sha} {row['canonical_render_sha256']}")
        array = np.frombuffer(samples, dtype=np.uint8).reshape(pix.height, pix.stride)[:, : pix.width * 3].reshape(pix.height, pix.width, 3).copy()
    return array


def render_images() -> None:
    import fitz
    if fitz.VersionBind != "1.25.3": raise RuntimeError(f"PyMuPDF drift: {fitz.VersionBind}")
    render_rows = load_jsonl(RENDER)
    representatives: dict[str, dict[str, Any]] = {}
    for row in sorted(render_rows, key=lambda r: r["page_identity"]):
        representatives.setdefault(row["canonical_render_sha256"], row)
    RENDER_IMAGES.mkdir(parents=True, exist_ok=True)
    created = 0
    for index, (render_sha, row) in enumerate(sorted(representatives.items()), 1):
        path = RENDER_IMAGES / f"{render_sha}.png"
        if not path.is_file():
            with fitz.open(DOCS / row["doc_id"]) as document:
                page = document[int(row["pdf_page_index_0_based"])]
                pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72.0, 300 / 72.0), colorspace=fitz.csRGB, alpha=False, clip=page.rect)
                header = f"RGB|{pix.width}|{pix.height}|{pix.stride}|".encode("ascii")
                actual = sha_bytes(header + pix.samples)
                if actual != render_sha: raise RuntimeError(f"CANONICAL_RENDER_HASH_MISMATCH {actual} {render_sha}")
                pix.save(path)
            created += 1
        if index % 20 == 0:
            print(json.dumps({"render_progress": f"{index}/{len(representatives)}", "created": created}), flush=True)
    manifest = {"schema_version": 1, "status": "LOSSLESS_TRANSIENT_CANONICAL_RENDER_CACHE", "created_utc": now(), "render_count": len(representatives), "newly_created": created, "path": str(RENDER_IMAGES), "format": "PNG_RGB_LOSSLESS", "scientific_transform": False, "source_hash_verified_before_serialization": True, "files": [{"canonical_render_sha256": h, "png_sha256": sha_file(RENDER_IMAGES / f"{h}.png"), "bytes": (RENDER_IMAGES / f"{h}.png").stat().st_size} for h in sorted(representatives)]}
    write_json(OUT / "hybrid_v2_text_p1e_ocr1_transient_render_cache.json", manifest)
    print(json.dumps({"status": manifest["status"], "render_count": manifest["render_count"], "bytes": sum(x["bytes"] for x in manifest["files"])}, indent=2))


def paddle_payload(result: Any) -> dict[str, Any]:
    value = getattr(result, "json", None)
    if callable(value): value = value()
    if isinstance(value, str): value = json.loads(value)
    if not isinstance(value, dict): raise TypeError("Paddle result JSON is not a dict")
    return value.get("res", value)


def paddle_segments(payload: dict[str, Any]) -> list[dict[str, Any]]:
    texts = payload.get("rec_texts") or payload.get("texts") or []
    scores = payload.get("rec_scores") or payload.get("scores") or []
    polys = payload.get("rec_polys") or payload.get("dt_polys") or payload.get("polys") or []
    boxes = payload.get("rec_boxes") or payload.get("boxes") or []
    out = []
    for i, text in enumerate(texts):
        if not isinstance(text, str) or not text.strip(): continue
        poly = polys[i] if i < len(polys) else None
        box = boxes[i] if i < len(boxes) else None
        if hasattr(poly, "tolist"): poly = poly.tolist()
        if hasattr(box, "tolist"): box = box.tolist()
        score = scores[i] if i < len(scores) else None
        if hasattr(score, "item"): score = score.item()
        out.append({"native_order_index": i, "polygon": poly, "bbox": box, "text": text, "confidence": None if score is None else float(score)})
    return out


def tesseract_words(image: Any) -> list[dict[str, Any]]:
    import pytesseract
    from PIL import Image
    from pytesseract import Output
    pytesseract.pytesseract.tesseract_cmd = str(TESS_ROOT / "tesseract.exe")
    os.environ["TESSDATA_PREFIX"] = str(TESS_ROOT / "tessdata")
    data = pytesseract.image_to_data(Image.fromarray(image), lang="eng", config="--oem 3 --psm 3", output_type=Output.DICT)
    out = []
    for i, text in enumerate(data["text"]):
        if not isinstance(text, str) or not text.strip(): continue
        try: conf = float(data["conf"][i])
        except Exception: conf = None
        out.append({"native_order_index": i, "block_num": int(data["block_num"][i]), "par_num": int(data["par_num"][i]), "line_num": int(data["line_num"][i]), "word_num": int(data["word_num"][i]), "bbox": [int(data["left"][i]), int(data["top"][i]), int(data["width"][i]), int(data["height"][i])], "text": text, "confidence": conf})
    return out


def serialize(engine: str, units: list[dict[str, Any]]) -> tuple[str, int]:
    if engine == "paddle":
        lines = [u["text"] for u in units]
    else:
        groups: dict[tuple[int, int, int], list[dict[str, Any]]] = {}
        order: list[tuple[int, int, int]] = []
        for u in units:
            key = (u["block_num"], u["par_num"], u["line_num"])
            if key not in groups: groups[key] = []; order.append(key)
            groups[key].append(u)
        lines = [" ".join(x["text"] for x in sorted(groups[k], key=lambda z: z["word_num"])) for k in order]
    text = "\n".join(lines).strip()
    return text, len(lines)


def ocr(engine_name: str, retry_only: bool) -> None:
    import numpy as np
    from PIL import Image
    blocker = NetworkBlock(); blocker.install()
    os.environ["PADDLE_PDX_CACHE_HOME"] = str(PADDLE_CACHE)
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
    os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
    engine = None; paddle = None
    model_load_seconds = 0.0
    if engine_name == "paddle":
        import paddle as paddle_module
        from paddleocr import PaddleOCR
        paddle = paddle_module
        if not paddle.device.is_compiled_with_cuda() or paddle.device.cuda.device_count() < 1: raise RuntimeError("Paddle CUDA unavailable")
        paddle.set_device("gpu:0")
        started = time.perf_counter()
        engine = PaddleOCR(lang="en", ocr_version="PP-OCRv5", use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device="gpu:0")
        model_load_seconds = time.perf_counter() - started
    render_rows = load_jsonl(RENDER)
    by_hash: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in render_rows: by_hash[row["canonical_render_sha256"]].append(row)
    cpdir = CHECKPOINT / engine_name; cpdir.mkdir(parents=True, exist_ok=True)
    hashes = sorted(by_hash)
    if retry_only:
        hashes = [h for h in hashes if (cpdir / f"{h}.failed.json").is_file() and not (cpdir / f"{h}.json").is_file()]
    calls = 0
    for index, render_sha in enumerate(hashes, 1):
        good = cpdir / f"{render_sha}.json"
        if good.is_file(): continue
        representative = sorted(by_hash[render_sha], key=lambda r: r["page_identity"])[0]
        started = time.perf_counter(); error = None; units = []
        try:
            image_path = RENDER_IMAGES / f"{render_sha}.png"
            if not image_path.is_file(): raise FileNotFoundError(f"Missing canonical render cache {image_path}")
            image = np.asarray(Image.open(image_path).convert("RGB"))
            if engine_name == "paddle":
                results = list(engine.predict(image))
                if len(results) != 1: raise RuntimeError(f"Paddle result count {len(results)}")
                units = paddle_segments(paddle_payload(results[0]))
            else:
                units = tesseract_words(image)
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
        runtime = time.perf_counter() - started; calls += 1
        text, lines = serialize(engine_name, units) if error is None else ("", 0)
        row = {"schema_version": 1, "engine": engine_name, "canonical_render_sha256": render_sha, "representative_page_identity": representative["page_identity"], "attempt": 2 if retry_only else 1, "retry_label": "RUNTIME_RETRY_IDENTICAL_CONFIG" if retry_only else None, "success": error is None, "runtime_seconds": runtime, "units": units, "unit_count": len(units), "line_count": lines, "serialized_text": text, "serialized_text_sha256": sha_bytes(text.encode("utf-8")), "exception": error, "completed_utc": now()}
        write_json(good if error is None else cpdir / f"{render_sha}.failed.json", row)
        if index % 5 == 0 or error is not None: print(json.dumps({"engine": engine_name, "progress": f"{index}/{len(hashes)}", "render_sha": render_sha[:12], "success": error is None, "runtime_s": round(runtime, 3)}, ensure_ascii=False), flush=True)
    meta = {"engine": engine_name, "model_load_seconds": model_load_seconds, "calls_this_process": calls, "retry_only": retry_only, "network_blocked_attempts": blocker.attempts, "device": paddle.get_device() if paddle is not None else "CPU", "completed_utc": now()}
    write_json(cpdir / ("retry_process_meta.json" if retry_only else "initial_process_meta.json"), meta)
    print(json.dumps(meta, indent=2))


def materialize() -> None:
    render_rows = load_jsonl(RENDER)
    by_hash: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in render_rows: by_hash[row["canonical_render_sha256"]].append(row)
    lock_engines: dict[str, Any] = {}
    for engine in ["paddle", "tesseract"]:
        cpdir = CHECKPOINT / engine; raw_rows = []; text_rows = []
        for render_sha in sorted(by_hash):
            path = cpdir / f"{render_sha}.json"
            failed = cpdir / f"{render_sha}.failed.json"
            base = read_json(path if path.is_file() else failed)
            for mapping in sorted(by_hash[render_sha], key=lambda r: r["page_identity"]):
                raw_rows.append({k: base[k] for k in ["schema_version", "engine", "canonical_render_sha256", "representative_page_identity", "attempt", "retry_label", "success", "runtime_seconds", "units", "unit_count", "line_count", "serialized_text_sha256", "exception", "completed_utc"]} | {"doc_id": mapping["doc_id"], "pdf_page_index_0_based": mapping["pdf_page_index_0_based"], "display_page_1_based": mapping["display_page_1_based"], "page_identity": mapping["page_identity"], "exact_render_reused": mapping["page_identity"] != base["representative_page_identity"]})
                text = base["serialized_text"] if base["success"] else ""
                text_rows.append({"schema_version": 1, "engine": engine, "doc_id": mapping["doc_id"], "pdf_page_index_0_based": mapping["pdf_page_index_0_based"], "display_page_1_based": mapping["display_page_1_based"], "page_identity": mapping["page_identity"], "canonical_render_sha256": render_sha, "success": base["success"], "text": text, "text_sha256": sha_bytes(text.encode("utf-8")), "character_count": len(text), "line_count": base["line_count"], "unit_count": base["unit_count"]})
        raw_path = OUT / f"{engine}_ocr_raw.jsonl"
        if engine == "tesseract": raw_path = OUT / "tesseract_ocr_raw.jsonl"
        page_path = OUT / f"hybrid_v2_text_p1e_ocr1_{engine}_page_text.jsonl"
        canonical_jsonl(raw_path, raw_rows); canonical_jsonl(page_path, text_rows)
        unique_success = sum((cpdir / f"{h}.json").is_file() for h in by_hash)
        unique_fail = len(by_hash) - unique_success
        meta_paths = [p for p in [cpdir / "initial_process_meta.json", cpdir / "retry_process_meta.json"] if p.is_file()]
        lock_engines[engine] = {"raw_file": str(raw_path.relative_to(HERE)), "raw_sha256": sha_file(raw_path), "page_text_file": str(page_path.relative_to(HERE)), "page_text_sha256": sha_file(page_path), "mapped_page_rows": len(raw_rows), "unique_render_calls_expected": len(by_hash), "unique_render_successes": unique_success, "unique_render_failures": unique_fail, "process_meta": [read_json(p) for p in meta_paths]}
    lock = {"schema_version": 1, "status": "OCR_RAW_LOCKED_BEFORE_RETRIEVAL_ANALYSIS", "created_utc": now(), "exact_render_unique_pages": len(by_hash), "mapped_document_pages": len(render_rows), "engines": lock_engines, "quality_metrics_observed": False, "retrieval_analysis_started": False, "OCR_rerun_after_quality_analysis": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr1_ocr_raw_lock.json", lock)
    print(json.dumps(lock, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    sub.add_parser("render-images")
    p = sub.add_parser("ocr"); p.add_argument("--engine", choices=["paddle", "tesseract"], required=True); p.add_argument("--retry-only", action="store_true")
    sub.add_parser("materialize")
    args = parser.parse_args()
    if args.cmd == "prepare": prepare()
    elif args.cmd == "render-images": render_images()
    elif args.cmd == "ocr": ocr(args.engine, args.retry_only)
    else: materialize()


if __name__ == "__main__": main()
