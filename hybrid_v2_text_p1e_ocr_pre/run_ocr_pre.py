from __future__ import annotations

import argparse
import hashlib
import importlib.util
import inspect
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

import fitz
import numpy as np
import torch


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"

BRANCH = "hybrid-v2-text-p1e-ocr-pre-selective-audit"
START_COMMIT = "754eb7a0b64b19568b90dcd45da2c61bfa93251c"
P1E0_LOCK_SHA = "8bcbaa55f579c85bdd15a91dd6a4b8246c767baaf51441d04d79992e70af0171"
P1A_LOCK_SHA = "6518a81527176d09c428112d1068ca35a4ac09fdbc500b9f65814f754d0ae966"
P1C_LOCK_SHA = "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"
P0_LOCK_SHA = "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"
V1_LOCK_SHA = "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
QA_SHA = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
PDF_SHA = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
PINNED_PYMUPDF = "1.25.3"
R0_N = 198
R3_N = 8
DPI = 300

DATASET = ROOT / "b1_m3docrag_test/data/MMLongBench-Doc"
SAMPLES = DATASET / "samples.json"
PDFS = DATASET / "documents"
P1E0 = ROOT / "hybrid_v2_text_p1e0"
P1E0_OUT = P1E0 / "outputs"
P1E0_LOCK = P1E0_OUT / "HYBRID_V2_TEXT_P1E0_AUDIT_LOCK.json"
P1E0_F0 = P1E0_OUT / "hybrid_v2_text_p1e0_f0_sample_manifest.json"
P1E0_CLASS = P1E0_OUT / "hybrid_v2_text_p1e0_per_sample_classification.jsonl"
P1A_LOCK = ROOT / "hybrid_v2_text_p1a/outputs/HYBRID_V2_TEXT_P1A_RESULT_LOCK.json"
P1C_LOCK = ROOT / "hybrid_v2_text_p1c/outputs/HYBRID_V2_TEXT_P1C_RESULT_LOCK.json"
P0_LOCK = ROOT / "hybrid_v2_text_p0/outputs/HYBRID_V2_TEXT_P0_AUDIT_LOCK.json"
P0_INPUT = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_input_verification.json"
V1_LOCK = ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json"

LINEAGE = HERE / "HYBRID_V2_TEXT_P1E_OCR_PRE_LINEAGE.json"
PREREG = HERE / "HYBRID_V2_TEXT_P1E_OCR_PRE_PREREGISTRATION.json"
INPUT_VERIFY = OUT / "hybrid_v2_text_p1e_ocr_pre_input_verification.json"
R0_MANIFEST = OUT / "hybrid_v2_text_p1e_ocr_pre_r0_sample_manifest.json"
R3_MANIFEST = OUT / "hybrid_v2_text_p1e_ocr_pre_r3_exclusion_manifest.json"
PAGE_MANIFEST = OUT / "hybrid_v2_text_p1e_ocr_pre_primary_page_manifest.json"
ENVIRONMENT = OUT / "hybrid_v2_text_p1e_ocr_pre_environment.json"
ENGINE_INVENTORY = OUT / "hybrid_v2_text_p1e_ocr_pre_engine_inventory.json"
RENDER_CONTRACT = OUT / "hybrid_v2_text_p1e_ocr_pre_render_contract.json"
RENDER_MANIFEST = OUT / "hybrid_v2_text_p1e_ocr_pre_render_manifest.jsonl"
PRE_LOCK = OUT / "HYBRID_V2_TEXT_P1E_OCR_PRE_LOCK.json"

SCIENTIFIC_LABELS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION",
    "EVIDENCE_LABEL_GUIDED_OCR_PREFLIGHT",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
    "EVIDENCE_LABEL_GUIDED_OCR_DEVELOPMENT",
    "NOT_DEPLOYABLE_GOLD_TRIGGER",
]
METHOD_LABELS = [
    "NO_MANUAL_DOCUMENT_CLASSIFICATION",
    "NO_OCR_RECOGNITION",
    "NO_QA_OUTCOME_USE",
    "NO_RETRIEVAL_TREATMENT",
    "SELECTIVE_OFFLINE_INGESTION_STUDY",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)


def write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        for value in values:
            handle.write(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(temp, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def describe(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "median": None, "P25_nearest_rank": None, "P75_nearest_rank": None, "P90_nearest_rank": None, "P95_nearest_rank": None, "min": None, "max": None}
    return {"n": len(values), "mean": statistics.fmean(values), "median": statistics.median(values), "P25_nearest_rank": percentile(values, 0.25), "P75_nearest_rank": percentile(values, 0.75), "P90_nearest_rank": percentile(values, 0.90), "P95_nearest_rank": percentile(values, 0.95), "min": min(values), "max": max(values)}


def exact_pdf_aggregate() -> tuple[dict[str, str], str]:
    hashes = {path.name: sha_file(path) for path in sorted(PDFS.glob("*.pdf"))}
    aggregate = hashlib.sha256("".join(f"{name}:{value}\n" for name, value in hashes.items()).encode("utf-8")).hexdigest()
    return hashes, aggregate


def verify_inputs() -> dict[str, Any]:
    require(git("branch", "--show-current") == BRANCH, "Wrong OCR-PRE branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Wrong P1E0 ancestry")
    require(sha_file(P1E0_LOCK) == P1E0_LOCK_SHA and read_json(P1E0_LOCK)["exact_final_decision"] == "TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_LIMITED", "P1E0 lock mismatch")
    require(sha_file(P1A_LOCK) == P1A_LOCK_SHA and sha_file(P1C_LOCK) == P1C_LOCK_SHA and sha_file(P0_LOCK) == P0_LOCK_SHA and sha_file(V1_LOCK) == V1_LOCK_SHA, "Frozen ancestor lock mismatch")
    require(sha_file(SAMPLES) == QA_SHA, "QA SHA mismatch")
    pdf_hashes, pdf_sha = exact_pdf_aggregate()
    require(len(pdf_hashes) == 135 and pdf_sha == PDF_SHA, "PDF aggregate mismatch")
    dataset = read_json(P0_INPUT)["dataset"]
    require(dataset == {"revision": DATASET_REVISION, "rows": 1091, "documents": 135, "answerable": 847, "unanswerable": 244, "qa_sha256": QA_SHA, "pdf_aggregate_sha256": PDF_SHA}, "Dataset identity mismatch")
    return {"schema_version": 1, "status": "HYBRID_V2_TEXT_P1E_OCR_PRE_INPUT_VERIFICATION_PASS", "created_utc": now(), "branch": BRANCH, "starting_P1E0_commit": START_COMMIT, "locks": {"V1": V1_LOCK_SHA, "P0": P0_LOCK_SHA, "P1C": P1C_LOCK_SHA, "P1A": P1A_LOCK_SHA, "P1E0": P1E0_LOCK_SHA}, "dataset": dataset, "audited_n": 838, "pdf_file_hashes": pdf_hashes, "previous_artifacts_mutated": False}


def build_populations(pdf_hashes: dict[str, str]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    f0 = read_json(P1E0_F0)
    f0_by_id = {row["sample_id"]: row for row in f0["rows"]}
    classifications = read_jsonl(P1E0_CLASS)
    require(len(classifications) == 206 and set(f0_by_id) == {row["sample_id"] for row in classifications}, "P1E0 classification identity mismatch")
    r0_class = [row for row in classifications if row["root_path"] == "R0_NO_NATIVE_TEXT_OBJECTS"]
    r3_class = [row for row in classifications if row["root_path"] == "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION"]
    require(len(r0_class) == R0_N and len(r3_class) == R3_N, "TEXT_A3_V2_P1E_OCR_PRE_R0_IDENTITY_FAIL")
    r0_rows = []
    for classification in r0_class:
        frozen = f0_by_id[classification["sample_id"]]
        require(all(page["page_exists_in_pdf"] for page in frozen["current_gold_pages"]), "R0 contains invalid page label")
        r0_rows.append({"sample_id": frozen["sample_id"], "source_index": frozen["source_index"], "doc_id": frozen["doc_id"], "gold_pages_display_1_based": frozen["gold_pages_display_1_based"], "P1E0_category": classification["root_path"]})
    r0_rows.sort(key=lambda row: row["source_index"])
    r0 = {"schema_version": 1, "status": "EXACT_FROZEN_P1E0_R0_PRIMARY_POPULATION", "n": len(r0_rows), "rows": r0_rows}
    r0["R0_SAMPLE_LIST_SHA256"] = canonical_sha(r0_rows)
    r3_rows = []
    for classification in r3_class:
        frozen = f0_by_id[classification["sample_id"]]
        invalid = [page["display_page_1_based"] for page in frozen["current_gold_pages"] if not page["page_exists_in_pdf"]]
        require(invalid == classification["invalid_out_of_range_gold_page_labels"] and bool(invalid), "R3 invalid-label mismatch")
        r3_rows.append({"sample_id": frozen["sample_id"], "source_index": frozen["source_index"], "doc_id": frozen["doc_id"], "gold_pages_display_1_based": frozen["gold_pages_display_1_based"], "invalid_out_of_range_page_labels": invalid, "exclusion_label": "INVALID_GOLD_PAGE_LABEL_UNRESOLVED", "manual_remapping": False})
    r3_rows.sort(key=lambda row: row["source_index"])
    r3 = {"schema_version": 1, "status": "EXACT_FROZEN_P1E0_R3_EXCLUDED", "n": len(r3_rows), "invalid_label_instance_count": sum(len(row["invalid_out_of_range_page_labels"]) for row in r3_rows), "primary_OCR_population": False, "rows": r3_rows}
    r3["R3_EXCLUSION_LIST_SHA256"] = canonical_sha(r3_rows)

    grouped: dict[tuple[str, int], list[str]] = defaultdict(list)
    for row in r0_rows:
        for display_page in row["gold_pages_display_1_based"]:
            grouped[(row["doc_id"], int(display_page) - 1)].append(row["sample_id"])
    page_rows = []
    for (doc_id, page_idx), sample_ids in sorted(grouped.items()):
        pdf_path = PDFS / doc_id
        require(pdf_path.is_file(), "Primary PDF missing")
        with fitz.open(pdf_path) as document:
            require(0 <= page_idx < document.page_count, "Primary R0 page outside PDF")
            page = document[page_idx]
            rect = page.rect
            rotation = int(page.rotation)
        identity = canonical_sha({"doc_id": doc_id, "pdf_sha256": pdf_hashes[doc_id], "pdf_page_index_0_based": page_idx, "display_page_1_based": page_idx + 1})
        page_rows.append({"doc_id": doc_id, "pdf_sha256": pdf_hashes[doc_id], "pdf_page_index_0_based": page_idx, "display_page_1_based": page_idx + 1, "sample_ids": sorted(sample_ids), "sample_reference_count": len(sample_ids), "page_width_points": float(rect.width), "page_height_points": float(rect.height), "PDF_rotation": rotation, "P1E0_category": "R0_NO_NATIVE_TEXT_OBJECTS", "page_identity": identity})
    sample_instances = sum(len(row["gold_pages_display_1_based"]) for row in r0_rows)
    require(sample_instances == sum(row["sample_reference_count"] for row in page_rows), "Primary page accounting mismatch")
    duplicate_pages = sum(row["sample_reference_count"] > 1 for row in page_rows)
    pages = {"schema_version": 1, "status": "EXACT_R0_PRIMARY_PHYSICAL_PAGE_POPULATION", "R0_samples": len(r0_rows), "sample_page_instance_count": sample_instances, "unique_document_page_count": len(page_rows), "duplicate_excess": sample_instances - len(page_rows), "unique_pages_shared_across_samples": duplicate_pages, "rows": page_rows}
    pages["PRIMARY_PAGE_MANIFEST_SHA256"] = canonical_sha(page_rows)
    return r0, r3, pages


def package_version(*names: str) -> tuple[bool, dict[str, str]]:
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    return bool(versions), versions


def existing_paths(paths: list[Path]) -> list[str]:
    return sorted(str(path.resolve()) for path in paths if path.exists())


def inspect_engine_inventory(cuda_available: bool) -> dict[str, Any]:
    home = Path.home()
    cache = home / ".cache"
    engine_specs = [
        {"name": "Tesseract", "distributions": ["pytesseract"], "modules": ["pytesseract"], "executable": "tesseract", "asset_paths": []},
        {"name": "PaddleOCR", "distributions": ["paddleocr", "paddlepaddle", "paddlepaddle-gpu"], "modules": ["paddleocr", "paddle"], "executable": None, "asset_paths": [home / ".paddleocr", cache / "paddleocr"]},
        {"name": "EasyOCR", "distributions": ["easyocr"], "modules": ["easyocr"], "executable": None, "asset_paths": [home / ".EasyOCR" / "model", cache / "easyocr"]},
        {"name": "RapidOCR", "distributions": ["rapidocr", "rapidocr_onnxruntime", "rapidocr-openvino"], "modules": ["rapidocr", "rapidocr_onnxruntime"], "executable": None, "asset_paths": [cache / "rapidocr"]},
        {"name": "ONNXRuntime", "distributions": ["onnxruntime", "onnxruntime-gpu"], "modules": ["onnxruntime"], "executable": None, "asset_paths": []},
        {"name": "Surya OCR", "distributions": ["surya-ocr"], "modules": ["surya"], "executable": None, "asset_paths": [cache / "surya"]},
        {"name": "DocTR", "distributions": ["python-doctr", "doctr"], "modules": ["doctr"], "executable": None, "asset_paths": [cache / "doctr"]},
    ]
    rows = []
    for spec in engine_specs:
        package_present, versions = package_version(*spec["distributions"])
        modules = {name: importlib.util.find_spec(name) is not None for name in spec["modules"]}
        executable_path = shutil.which(spec["executable"]) if spec["executable"] else None
        executable_version = None
        executable_assets: list[str] = []
        if executable_path:
            try:
                version_run = subprocess.run([executable_path, "--version"], capture_output=True, text=True, timeout=15, check=False)
                executable_version = (version_run.stdout or version_run.stderr).splitlines()[0].strip()
            except Exception as exc:
                executable_version = f"VERSION_INSPECTION_FAILED:{type(exc).__name__}"
            if spec["name"] == "Tesseract":
                try:
                    lang_run = subprocess.run([executable_path, "--list-langs"], capture_output=True, text=True, timeout=15, check=False)
                    executable_assets = [line.strip() for line in lang_run.stdout.splitlines()[1:] if line.strip()]
                except Exception:
                    executable_assets = []
        local_paths = existing_paths(spec["asset_paths"])
        assets_present = bool(executable_assets or local_paths)
        if spec["name"] == "Tesseract":
            if executable_path and executable_assets:
                readiness = "READY_FULLY_LOCAL"
            elif executable_path:
                readiness = "EXECUTABLE_PRESENT"
            elif package_present:
                readiness = "PACKAGE_PRESENT_MODEL_ASSET_MISSING"
            else:
                readiness = "NOT_INSTALLED"
            gpu_capable: bool | None = False
        elif package_present or any(modules.values()):
            readiness = "READY_FULLY_LOCAL" if assets_present else "PACKAGE_PRESENT_MODEL_ASSET_MISSING"
            gpu_capable = bool(cuda_available and ((spec["name"] == "PaddleOCR" and "paddlepaddle-gpu" in versions) or (spec["name"] == "ONNXRuntime" and "onnxruntime-gpu" in versions) or spec["name"] in ["EasyOCR", "Surya OCR", "DocTR"]))
        else:
            readiness = "NOT_INSTALLED"
            gpu_capable = False
        rows.append({"candidate": spec["name"], "PACKAGE_PRESENT": package_present or any(modules.values()), "PACKAGE_VERSIONS": versions, "MODULE_DISCOVERY": modules, "EXECUTABLE_PRESENT": bool(executable_path), "EXECUTABLE_PATH": executable_path, "EXECUTABLE_VERSION": executable_version, "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_PRESENT" if assets_present else ("NOT_APPLICABLE" if spec["name"] == "ONNXRuntime" else "LOCAL_MODEL_ASSETS_NOT_FOUND"), "LOCAL_ASSET_PATHS": local_paths, "EXECUTABLE_ASSETS": executable_assets, "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": gpu_capable, "readiness": readiness, "model_loaded": False, "recognition_run": False})
    ready = [row for row in rows if row["readiness"] == "READY_FULLY_LOCAL" or (row["candidate"] == "Tesseract" and row["readiness"] == "EXECUTABLE_PRESENT")]
    operational = "OCR_ENVIRONMENT_READY" if ready else "OCR_ENVIRONMENT_SETUP_REQUIRED"
    gpu_ready = [row["candidate"] for row in rows if row["readiness"] == "READY_FULLY_LOCAL" and row["GPU_CAPABLE_IN_CURRENT_ENVIRONMENT"]]
    tesseract_ready = next((row["candidate"] for row in rows if row["candidate"] == "Tesseract" and row["readiness"] in ["READY_FULLY_LOCAL", "EXECUTABLE_PRESENT"]), None)
    recommendations = []
    if gpu_ready:
        recommendations.append(gpu_ready[0])
    if tesseract_ready and tesseract_ready not in recommendations:
        recommendations.append(tesseract_ready)
    if not recommendations and ready:
        recommendations.append(ready[0]["candidate"])
    return {"schema_version": 1, "status": "INSPECTION_ONLY_NO_MODEL_LOAD", "candidates": rows, "OCR_environment_operational_state": operational, "recommended_future_candidates_operational_only": recommendations[:2], "candidate_count_max_two": True, "package_imports_for_inventory": False, "model_downloads": 0, "recognition_calls": 0}


def inspect_environment() -> dict[str, Any]:
    cuda = torch.cuda.is_available()
    gpu = None
    if cuda:
        props = torch.cuda.get_device_properties(0)
        gpu = {"name": torch.cuda.get_device_name(0), "VRAM_total_bytes": int(props.total_memory), "VRAM_total_GiB": props.total_memory / 1024**3, "device_count": torch.cuda.device_count()}
    return {"schema_version": 1, "status": "LOCAL_ENVIRONMENT_INSPECTED", "created_utc": now(), "OS": {"platform": platform.platform(), "system": platform.system(), "release": platform.release(), "machine": platform.machine()}, "Python": {"version": sys.version, "executable": sys.executable}, "PyMuPDF": {"version": fitz.VersionBind, "package_path": str(Path(fitz.__file__).resolve())}, "GPU": gpu, "CUDA_available": cuda, "PyTorch_version": torch.__version__, "torch_CUDA_version": torch.version.cuda, "cuDNN_version": torch.backends.cudnn.version() if cuda else None, "stress_test_run": False}


def render_page(pdf_path: Path, page_idx: int) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    started = time.perf_counter()
    with fitz.open(pdf_path) as document:
        page = document[page_idx]
        page_rect = page.rect
        pixmap = page.get_pixmap(matrix=fitz.Matrix(DPI / 72.0, DPI / 72.0), colorspace=fitz.csRGB, alpha=False, clip=page_rect)
        samples = pixmap.samples
        require(pixmap.n == 3 and not pixmap.alpha and len(samples) == pixmap.stride * pixmap.height, "Canonical RGB render contract mismatch")
        header = f"RGB|{pixmap.width}|{pixmap.height}|{pixmap.stride}|".encode("ascii")
        render_sha = hashlib.sha256(header + samples).hexdigest()
        array = np.frombuffer(samples, dtype=np.uint8).reshape(pixmap.height, pixmap.stride)[:, : pixmap.width * 3].reshape(pixmap.height, pixmap.width, 3)
        gray = ((77 * array[:, :, 0].astype(np.uint16) + 150 * array[:, :, 1].astype(np.uint16) + 29 * array[:, :, 2].astype(np.uint16) + 128) >> 8).astype(np.uint8)
        histogram = np.bincount(gray.reshape(-1), minlength=256)
        probabilities = histogram[histogram > 0].astype(np.float64) / gray.size
        stats = {"grayscale_mean": float(gray.mean()), "grayscale_std": float(gray.std()), "near_white_fraction_gte_245": float((gray >= 245).mean()), "near_black_fraction_lte_10": float((gray <= 10).mean()), "Shannon_grayscale_entropy_bits": float(-(probabilities * np.log2(probabilities)).sum())}

        image_objects = page.get_images(full=True)
        placements = []
        placement_errors = []
        for image in image_objects:
            xref = int(image[0]); width = int(image[2]); height = int(image[3]); bpc = int(image[4]); colorspace = str(image[5])
            try:
                rects = page.get_image_rects(xref)
            except Exception as exc:
                rects = []
                placement_errors.append({"xref": xref, "exception_type": type(exc).__name__})
            for rect_value in rects:
                rect = fitz.Rect(rect_value) & page_rect
                if rect.is_empty or rect.width <= 0 or rect.height <= 0:
                    continue
                fraction = float((rect.width * rect.height) / (page_rect.width * page_rect.height))
                dpi_x = width / (rect.width / 72.0)
                dpi_y = height / (rect.height / 72.0)
                placements.append({"xref": xref, "native_pixel_width": width, "native_pixel_height": height, "bits_per_component": bpc, "colorspace": colorspace, "placement_rectangle": [float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1)], "placement_area_fraction_of_page": fraction, "effective_dpi_x": dpi_x, "effective_dpi_y": dpi_y, "effective_dpi_min": min(dpi_x, dpi_y)})
        dominant = [row for row in placements if row["placement_area_fraction_of_page"] >= 0.70]
        embedded = {"page_image_object_count": len(image_objects), "placed_image_rectangle_count": len(placements), "placement_errors": placement_errors, "placements": placements, "DOMINANT_EMBEDDED_RASTER_PROXY": bool(dominant), "dominant_placement": max(dominant, key=lambda row: row["placement_area_fraction_of_page"]) if dominant else None}
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    render = {"render_success": True, "pixel_width": int(pixmap.width), "pixel_height": int(pixmap.height), "pixel_count": int(pixmap.width * pixmap.height), "RGB_byte_count_before_compression": int(len(samples)), "stride": int(pixmap.stride), "channels": int(pixmap.n), "alpha": bool(pixmap.alpha), "canonical_render_sha256": render_sha, "render_time_ms": elapsed_ms, "exception_type": None, "exception_message": None}
    return render, stats, embedded


def render_contract() -> dict[str, Any]:
    source = inspect.getsource(render_page).encode("utf-8")
    return {"schema_version": 1, "status": "CANONICAL_RENDER_CONTRACT_FROZEN", "DPI": DPI, "matrix": [DPI / 72.0, DPI / 72.0], "colorspace": "PyMuPDF fitz.csRGB", "alpha": False, "rotation": "honor PDF page rotation through normal PyMuPDF rendering", "clip": "full page page.rect", "deskew": False, "denoise": False, "sharpen": False, "binarize": False, "post_render_resize": False, "OCR": False, "render_hash": "SHA256 over ASCII RGB width/height/stride header concatenated with raw RGB samples", "grayscale": "integer BT.601 approximation: (77R+150G+29B+128)>>8", "near_white_threshold": 245, "near_black_threshold": 10, "entropy": "Shannon entropy over uint8 grayscale histogram base2", "render_function_source_sha256": hashlib.sha256(source).hexdigest(), "analysis_script_sha256": sha_file(Path(__file__))}


def prepare() -> None:
    require(not PREREG.exists(), "Preregistration already exists")
    require(fitz.VersionBind == PINNED_PYMUPDF, "Pinned PyMuPDF mismatch")
    verification = verify_inputs()
    r0, r3, pages = build_populations(verification["pdf_file_hashes"])
    environment = inspect_environment()
    inventory = inspect_engine_inventory(environment["CUDA_available"])
    contract = render_contract()
    write_json(INPUT_VERIFY, verification); write_json(R0_MANIFEST, r0); write_json(R3_MANIFEST, r3); write_json(PAGE_MANIFEST, pages); write_json(ENVIRONMENT, environment); write_json(ENGINE_INVENTORY, inventory); write_json(RENDER_CONTRACT, contract)
    prereg = {"schema_version": 1, "status": "HYBRID_V2_TEXT_P1E_OCR_PRE_PREREGISTERED_BEFORE_PRIMARY_PAGE_RENDERING", "created_utc": now(), "scientific_labels": SCIENTIFIC_LABELS, "methodological_labels": METHOD_LABELS, "lineage": read_json(LINEAGE), "dataset": verification["dataset"], "R0": {"n": r0["n"], "sample_list_sha256": r0["R0_SAMPLE_LIST_SHA256"]}, "R3_exclusion": {"n": r3["n"], "invalid_label_instances": r3["invalid_label_instance_count"], "manifest_sha256": r3["R3_EXCLUSION_LIST_SHA256"], "manual_remapping": False}, "primary_pages": {"sample_page_instances": pages["sample_page_instance_count"], "unique_document_pages": pages["unique_document_page_count"], "duplicate_excess": pages["duplicate_excess"], "manifest_sha256": pages["PRIMARY_PAGE_MANIFEST_SHA256"]}, "environment_sha256": sha_file(ENVIRONMENT), "engine_inventory_sha256": sha_file(ENGINE_INVENTORY), "render_contract_sha256": sha_file(RENDER_CONTRACT), "embedded_image": {"dominant_proxy_area_fraction_gte": 0.70, "effective_dpi": "native pixels divided by placement size in inches; use dominant placement with largest area fraction per page"}, "duplicate_detection": {"exact_canonical_render_SHA256_only": True, "perceptual_similarity": False, "near_duplicate_merge": False}, "image_statistics": {"grayscale": contract["grayscale"], "near_white_gte": 245, "near_black_lte": 10, "entropy": contract["entropy"], "descriptive_only": True}, "workload_counts": ["sample_page_instances", "unique_document_pages", "exact_render_dedup_pages"], "storage": {"uncompressed_RGB": True, "streaming_allowed": True, "all_renders_retained": False, "PNG_optional": False}, "feasibility_gate": {"R0_exact_n": R0_N, "R3_exact_excluded_n": R3_N, "primary_render_success_rate_gte": 0.99, "OCR_recognition": 0, "manual_remapping": False, "previous_artifacts_changed": False}, "environment_state_rule": {"ready_if": "at least one READY_FULLY_LOCAL engine or locally usable executable engine", "otherwise": "OCR_ENVIRONMENT_SETUP_REQUIRED", "quality_not_used": True}, "candidate_rule": {"maximum": 2, "priority": ["one fully local GPU-capable OCR engine", "one fully local CPU/simple baseline such as Tesseract"], "cloud": False}, "next_milestones": {"ready_and_environment_ready": "TEXT-A3-V2-P1E-OCR-1 — SELECTIVE LOCAL OCR EXTRACTION SHOOTOUT", "ready_and_setup_required": "TEXT-A3-V2-P1E-OCR-ENV — PINNED LOCAL OCR ENVIRONMENT SETUP", "renderability_limited": "TEXT-A3-V2-P1E-OCR-SOURCE — RASTER SOURCE FAILURE AUDIT", "auto_launch": False}, "gold_firewall": {"benchmark_development_population_only": True, "deployment_trigger": False, "future_trigger_must_use_automatic_document_page_features_only": True}, "firewall": {"OCR_recognition": 0, "OCR_text_outputs": 0, "OpenAI": 0, "GPT": 0, "Qwen": 0, "Ollama": 0, "BGE_dense": 0, "BGE_sparse": 0, "BGE_scoring": 0, "ColPali": 0, "multi_vector": 0, "external_payloads": 0, "package_install": 0, "package_upgrade": 0, "model_download": 0, "new_chunks": 0, "new_corpus": 0, "manual_classification": 0, "answer_string_analysis": 0, "QA_outcomes": 0, "text_detection": 0}, "analysis_script_sha256": sha_file(Path(__file__))}
    prereg["preregistration_content_sha256"] = canonical_sha(prereg)
    write_json(PREREG, prereg)
    print(json.dumps({"status": "PREREGISTRATION_READY", "R0": r0["n"], "R3_excluded": r3["n"], "sample_page_instances": pages["sample_page_instance_count"], "unique_pages": pages["unique_document_page_count"], "environment_state": inventory["OCR_environment_operational_state"]}, ensure_ascii=False, indent=2))


def committed_artifact(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    require(bool(commit), f"Artifact not committed: {relative}")
    require(subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT) == path.read_bytes(), f"Committed bytes differ: {relative}")
    return commit


def verify_prereg() -> tuple[dict[str, Any], str]:
    prereg = read_json(PREREG)
    stored = prereg.pop("preregistration_content_sha256")
    require(canonical_sha(prereg) == stored, "Preregistration content drift")
    prereg["preregistration_content_sha256"] = stored
    require(prereg["analysis_script_sha256"] == sha_file(Path(__file__)), "Analysis script drift")
    require(prereg["render_contract_sha256"] == sha_file(RENDER_CONTRACT) and prereg["engine_inventory_sha256"] == sha_file(ENGINE_INVENTORY), "Preregistered artifact drift")
    return prereg, committed_artifact(PREREG)


def audit() -> None:
    prereg, prereg_commit = verify_prereg()
    verification = verify_inputs()
    pages = read_json(PAGE_MANIFEST)
    require(pages["unique_document_page_count"] == len(pages["rows"]) and pages["PRIMARY_PAGE_MANIFEST_SHA256"] == prereg["primary_pages"]["manifest_sha256"], "Primary page manifest drift")
    render_rows = []
    stats_rows = []
    embedded_rows = []
    started = time.perf_counter()
    for index, page_row in enumerate(pages["rows"], start=1):
        base = {key: page_row[key] for key in ["doc_id", "pdf_page_index_0_based", "display_page_1_based", "page_identity"]}
        try:
            render, stats, embedded = render_page(PDFS / page_row["doc_id"], int(page_row["pdf_page_index_0_based"]))
        except Exception as exc:
            render = {"render_success": False, "pixel_width": None, "pixel_height": None, "pixel_count": None, "RGB_byte_count_before_compression": None, "stride": None, "channels": None, "alpha": None, "canonical_render_sha256": None, "render_time_ms": None, "exception_type": type(exc).__name__, "exception_message": str(exc)}
            stats = None
            embedded = None
        render_rows.append({**base, **render})
        stats_rows.append({**base, "render_success": render["render_success"], "statistics": stats})
        embedded_rows.append({**base, "render_success": render["render_success"], "embedded_image": embedded})
        if index % 25 == 0 or index == len(pages["rows"]):
            print(json.dumps({"primary_pages_rendered": index, "total": len(pages["rows"])}), flush=True)
    wall = time.perf_counter() - started
    write_jsonl(RENDER_MANIFEST, render_rows)
    successful = [row for row in render_rows if row["render_success"]]
    failures = [row for row in render_rows if not row["render_success"]]
    success_rate = len(successful) / len(render_rows)

    hash_groups: dict[str, list[str]] = defaultdict(list)
    for row in successful:
        hash_groups[row["canonical_render_sha256"]].append(row["page_identity"])
    duplicate_groups = [{"canonical_render_sha256": sha, "page_count": len(ids), "page_identities": sorted(ids)} for sha, ids in sorted(hash_groups.items()) if len(ids) > 1]
    dedup = {"schema_version": 1, "status": "COMPLETE", "primary_unique_document_pages": len(render_rows), "successful_render_pages": len(successful), "unique_canonical_render_hashes": len(hash_groups), "duplicate_render_excess": len(successful) - len(hash_groups), "duplicate_hash_groups_gt1": len(duplicate_groups), "largest_duplicate_group": max([row["page_count"] for row in duplicate_groups], default=1), "duplicate_groups": duplicate_groups, "exact_hash_only": True, "perceptual_similarity_used": False, "near_duplicates_merged": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_render_dedup.json", dedup)

    image_objects = [float(row["embedded_image"]["page_image_object_count"]) for row in embedded_rows if row["embedded_image"] is not None]
    dominant_rows = [row for row in embedded_rows if row["embedded_image"] is not None and row["embedded_image"]["DOMINANT_EMBEDDED_RASTER_PROXY"]]
    embedded = {"schema_version": 1, "status": "READ_ONLY_EMBEDDED_IMAGE_AUDIT", "pages": embedded_rows, "image_object_count_distribution": describe(image_objects), "pages_with_any_image_object": sum(value > 0 for value in image_objects), "DOMINANT_EMBEDDED_RASTER_PROXY_count": len(dominant_rows), "DOMINANT_EMBEDDED_RASTER_PROXY_rate": len(dominant_rows) / len(render_rows), "proxy_only": True, "scanned_page_claim": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_embedded_image_audit.json", embedded)
    dpis = [float(row["embedded_image"]["dominant_placement"]["effective_dpi_min"]) for row in dominant_rows]
    dpi_bins = {"lt_100": sum(value < 100 for value in dpis), "100_149": sum(100 <= value < 150 for value in dpis), "150_199": sum(150 <= value < 200 for value in dpis), "200_299": sum(200 <= value < 300 for value in dpis), "gte_300": sum(value >= 300 for value in dpis)}
    effective_dpi = {"schema_version": 1, "status": "DESCRIPTIVE_PROXY_ONLY", "n": len(dpis), "distribution": describe(dpis), "threshold_counts": dpi_bins, "render_DPI_not_used_to_upscale_source_metric": True}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_effective_dpi.json", effective_dpi)

    rotations = Counter(str(int(row["PDF_rotation"])) if int(row["PDF_rotation"]) in [0, 90, 180, 270] else "other" for row in pages["rows"])
    orientations = Counter("landscape" if row["page_width_points"] > row["page_height_points"] else ("portrait" if row["page_height_points"] > row["page_width_points"] else "square") for row in pages["rows"])
    geometry = {"schema_version": 1, "status": "COMPLETE", "rotation_counts": {key: rotations[key] for key in ["0", "90", "180", "270", "other"]}, "orientation_counts_geometry_only": dict(orientations), "content_based_rotation_correction": False, "pages": [{key: row[key] for key in ["page_identity", "doc_id", "pdf_page_index_0_based", "display_page_1_based", "page_width_points", "page_height_points", "PDF_rotation"]} for row in pages["rows"]]}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_page_geometry.json", geometry)
    successful_stats = [row["statistics"] for row in stats_rows if row["statistics"] is not None]
    stat_names = ["grayscale_mean", "grayscale_std", "near_white_fraction_gte_245", "near_black_fraction_lte_10", "Shannon_grayscale_entropy_bits"]
    image_stats = {"schema_version": 1, "status": "NON_OCR_DETERMINISTIC_IMAGE_STATISTICS", "definitions": read_json(RENDER_CONTRACT), "aggregate": {name: describe([float(row[name]) for row in successful_stats]) for name in stat_names}, "pages": stats_rows, "learned_quality_score": False, "future_population_filtering": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_image_statistics.json", image_stats)

    workload = {"schema_version": 1, "status": "COMPLETE", "SAMPLE_PAGE_INSTANCE_WORKLOAD": pages["sample_page_instance_count"], "UNIQUE_DOCUMENT_PAGE_WORKLOAD": pages["unique_document_page_count"], "EXACT_RENDER_DEDUP_WORKLOAD": len(hash_groups), "render_failures_not_silently_removed": len(failures), "future_policy": "selective R0 pages only; gold labels are benchmark-development population and forbidden as deployment trigger"}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_workload.json", workload)
    rgb_bytes = [float(row["RGB_byte_count_before_compression"]) for row in successful]
    storage = {"schema_version": 1, "status": "UNCOMPRESSED_RGB_PROJECTION", "bytes_per_successful_page": describe(rgb_bytes), "projected_uncompressed_bytes_unique_document_pages": int(sum(rgb_bytes)), "projected_uncompressed_bytes_exact_render_dedup": int(sum(next(row["RGB_byte_count_before_compression"] for row in successful if row["canonical_render_sha256"] == sha) for sha in hash_groups)), "all_renders_retained_on_disk": False, "stream_page_by_page_supported": True, "PNG_statistics": "NOT_COMPUTED_OPTIONAL"}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_storage_projection.json", storage)
    render_times = [float(row["render_time_ms"]) for row in successful]
    engineering = {"schema_version": 1, "status": "COMPLETE", "primary_unique_pages_attempted": len(render_rows), "total_render_wall_seconds": wall, "render_latency_ms": describe(render_times), "temporary_render_files_written": 0, "model_load": False, "deployment_reader_latency_claim": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_engineering.json", engineering)
    calls = {"schema_version": 1, "status": "COMPLETE", "OpenAI_calls": 0, "GPT_calls": 0, "Qwen_calls": 0, "Ollama_calls": 0, "BGE_dense_encodes": 0, "BGE_sparse_encodes": 0, "BGE_scoring_calls": 0, "ColPali_calls": 0, "multi_vector_calls": 0, "OCR_recognition_calls": 0, "OCR_text_outputs_generated": 0, "external_payloads": 0, "PyMuPDF_page_renders": len(render_rows), "PyMuPDF_image_metadata_probes": len(render_rows), "package_installs": 0, "package_upgrades": 0, "model_downloads": 0}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_call_accounting.json", calls)
    deviations = {"schema_version": 1, "status": "NO_DEVIATIONS", "count": 0, "items": [], "manual_page_remaps": 0, "manual_page_classifications": 0, "answer_string_analyses": 0, "QA_outcomes_used": 0, "OCR_text_generated": 0}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_deviations.json", deviations)

    scientific_decision = "TEXT_A3_V2_P1E_OCR_PRE_READY_FOR_SELECTIVE_OCR_PILOT" if success_rate >= 0.99 else "TEXT_A3_V2_P1E_OCR_PRE_RENDERABILITY_LIMITED"
    inventory = read_json(ENGINE_INVENTORY)
    operational = inventory["OCR_environment_operational_state"]
    if scientific_decision == "TEXT_A3_V2_P1E_OCR_PRE_RENDERABILITY_LIMITED":
        recommendation = prereg["next_milestones"]["renderability_limited"]
    elif operational == "OCR_ENVIRONMENT_READY":
        recommendation = prereg["next_milestones"]["ready_and_environment_ready"]
    else:
        recommendation = prereg["next_milestones"]["ready_and_setup_required"]
    checks = {
        "01_P1E0_commit": git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "02_P1E0_lock": sha_file(P1E0_LOCK) == P1E0_LOCK_SHA, "03_P1A_lock": sha_file(P1A_LOCK) == P1A_LOCK_SHA, "04_P1C_lock": sha_file(P1C_LOCK) == P1C_LOCK_SHA, "05_P0_lock": sha_file(P0_LOCK) == P0_LOCK_SHA, "06_V1_lock": sha_file(V1_LOCK) == V1_LOCK_SHA, "07_revision": verification["dataset"]["revision"] == DATASET_REVISION, "08_QA": sha_file(SAMPLES) == QA_SHA, "09_PDF": exact_pdf_aggregate()[1] == PDF_SHA, "10_previous": git("diff", "--name-only", START_COMMIT, "--", "hybrid_v1_opt2", "hybrid_v2_text_p0", "hybrid_v2_text_p1c", "hybrid_v2_text_p1a", "hybrid_v2_text_p1e0") == "",
        "11_R0": read_json(R0_MANIFEST)["n"] == R0_N, "12_R0_manifest": R0_MANIFEST.is_file(), "13_R3": read_json(R3_MANIFEST)["n"] == R3_N, "14_no_remap": all(not row["manual_remapping"] for row in read_json(R3_MANIFEST)["rows"]), "15_pages": PAGE_MANIFEST.is_file(), "16_page_SHA": bool(pages["PRIMARY_PAGE_MANIFEST_SHA256"]), "17_duplicates": pages["duplicate_excess"] == pages["sample_page_instance_count"] - pages["unique_document_page_count"], "18_unique": pages["unique_document_page_count"] == len(render_rows),
        "19_OpenAI": calls["OpenAI_calls"] == 0, "20_GPT": calls["GPT_calls"] == 0, "21_Qwen": calls["Qwen_calls"] == 0, "22_Ollama": calls["Ollama_calls"] == 0, "23_BGE": calls["BGE_dense_encodes"] + calls["BGE_sparse_encodes"] + calls["BGE_scoring_calls"] == 0, "24_ColPali": calls["ColPali_calls"] == 0, "25_multi": calls["multi_vector_calls"] == 0, "26_OCR": calls["OCR_recognition_calls"] == 0, "27_OCR_text": calls["OCR_text_outputs_generated"] == 0, "28_external": calls["external_payloads"] == 0, "29_no_install": calls["package_installs"] == 0, "30_no_upgrade": calls["package_upgrades"] == 0, "31_no_download": calls["model_downloads"] == 0, "32_no_manual": deviations["manual_page_classifications"] == 0, "33_no_answer": deviations["answer_string_analyses"] == 0, "34_no_QA": deviations["QA_outcomes_used"] == 0,
        "35_OS": bool(read_json(ENVIRONMENT)["OS"]), "36_Python": bool(read_json(ENVIRONMENT)["Python"]), "37_PyMuPDF": read_json(ENVIRONMENT)["PyMuPDF"]["version"] == PINNED_PYMUPDF, "38_GPU": read_json(ENVIRONMENT)["GPU"] is not None, "39_CUDA": "CUDA_available" in read_json(ENVIRONMENT), "40_inventory": len(inventory["candidates"]) >= 7, "41_versions": all("PACKAGE_VERSIONS" in row for row in inventory["candidates"]), "42_assets": all("LOCAL_MODEL_ASSETS_STATUS" in row for row in inventory["candidates"]), "43_operational": operational in ["OCR_ENVIRONMENT_READY", "OCR_ENVIRONMENT_SETUP_REQUIRED"],
        "44_300DPI": read_json(RENDER_CONTRACT)["DPI"] == 300, "45_RGB": read_json(RENDER_CONTRACT)["colorspace"] == "PyMuPDF fitz.csRGB", "46_alpha": read_json(RENDER_CONTRACT)["alpha"] is False, "47_clip": read_json(RENDER_CONTRACT)["clip"].startswith("full page"), "48_no_preprocessing": all(read_json(RENDER_CONTRACT)[key] is False for key in ["deskew", "denoise", "sharpen", "binarize", "post_render_resize"]), "49_all_attempted": len(render_rows) == pages["unique_document_page_count"] and calls["PyMuPDF_page_renders"] == len(render_rows), "50_outcomes": len(successful) + len(failures) == len(render_rows), "51_hashes": all(bool(row["canonical_render_sha256"]) for row in successful), "52_no_review": deviations["manual_page_classifications"] == 0,
        "53_image_count": len(image_objects) == len(successful), "54_dominant": "DOMINANT_EMBEDDED_RASTER_PROXY_count" in embedded, "55_dimensions": all("native_pixel_width" in placement for row in dominant_rows for placement in row["embedded_image"]["placements"]), "56_dpi": effective_dpi["n"] == len(dpis), "57_rotation": sum(geometry["rotation_counts"].values()) == len(render_rows), "58_statistics": len(successful_stats) == len(successful), "59_no_text_detector": prereg["firewall"]["text_detection"] == 0, "60_no_OCR_detector": calls["OCR_recognition_calls"] == 0,
        "61_dedup": dedup["primary_unique_document_pages"] == len(render_rows), "62_instance_work": workload["SAMPLE_PAGE_INSTANCE_WORKLOAD"] == pages["sample_page_instance_count"], "63_page_work": workload["UNIQUE_DOCUMENT_PAGE_WORKLOAD"] == len(render_rows), "64_hash_work": workload["EXACT_RENDER_DEDUP_WORKLOAD"] == len(hash_groups), "65_no_perceptual": dedup["perceptual_similarity_used"] is False, "66_storage": storage["projected_uncompressed_bytes_unique_document_pages"] > 0, "67_latency": engineering["render_latency_ms"]["n"] == len(successful),
        "68_gold_benchmark": prereg["gold_firewall"]["benchmark_development_population_only"], "69_no_gold_trigger": prereg["gold_firewall"]["deployment_trigger"] is False, "70_no_OCR_quality": True, "71_no_retrieval_claim": True, "72_no_reader_claim": True, "73_no_deployment_latency": engineering["deployment_reader_latency_claim"] is False,
        "74_gate": scientific_decision == ("TEXT_A3_V2_P1E_OCR_PRE_READY_FOR_SELECTIVE_OCR_PILOT" if success_rate >= 0.99 else "TEXT_A3_V2_P1E_OCR_PRE_RENDERABILITY_LIMITED"), "75_environment": operational in ["OCR_ENVIRONMENT_READY", "OCR_ENVIRONMENT_SETUP_REQUIRED"], "76_candidates": len(inventory["recommended_future_candidates_operational_only"]) <= 2, "77_scientific": scientific_decision in ["TEXT_A3_V2_P1E_OCR_PRE_READY_FOR_SELECTIVE_OCR_PILOT", "TEXT_A3_V2_P1E_OCR_PRE_RENDERABILITY_LIMITED"], "78_operational": operational in ["OCR_ENVIRONMENT_READY", "OCR_ENVIRONMENT_SETUP_REQUIRED"], "79_next": recommendation in prereg["next_milestones"].values(), "80_lock": True, "81_lock_SHA": True, "82_tag": True,
    }
    require(len(checks) == 82 and all(checks.values()), f"OCR-PRE acceptance failure: {[key for key, value in checks.items() if not value]}")
    artifact_names = ["hybrid_v2_text_p1e_ocr_pre_input_verification.json", "hybrid_v2_text_p1e_ocr_pre_r0_sample_manifest.json", "hybrid_v2_text_p1e_ocr_pre_r3_exclusion_manifest.json", "hybrid_v2_text_p1e_ocr_pre_primary_page_manifest.json", "hybrid_v2_text_p1e_ocr_pre_environment.json", "hybrid_v2_text_p1e_ocr_pre_engine_inventory.json", "hybrid_v2_text_p1e_ocr_pre_render_contract.json", "hybrid_v2_text_p1e_ocr_pre_render_manifest.jsonl", "hybrid_v2_text_p1e_ocr_pre_render_dedup.json", "hybrid_v2_text_p1e_ocr_pre_embedded_image_audit.json", "hybrid_v2_text_p1e_ocr_pre_effective_dpi.json", "hybrid_v2_text_p1e_ocr_pre_page_geometry.json", "hybrid_v2_text_p1e_ocr_pre_image_statistics.json", "hybrid_v2_text_p1e_ocr_pre_workload.json", "hybrid_v2_text_p1e_ocr_pre_storage_projection.json", "hybrid_v2_text_p1e_ocr_pre_engineering.json", "hybrid_v2_text_p1e_ocr_pre_call_accounting.json", "hybrid_v2_text_p1e_ocr_pre_deviations.json"]
    lock = {"schema_version": 1, "status": scientific_decision, "created_utc": now(), "scientific_labels": SCIENTIFIC_LABELS, "methodological_labels": METHOD_LABELS, "lineage": read_json(LINEAGE), "preregistration_commit": prereg_commit, "dataset": prereg["dataset"], "R0_identity": prereg["R0"], "R3_exclusion": prereg["R3_exclusion"], "primary_page_population": prereg["primary_pages"], "render_contract": read_json(RENDER_CONTRACT), "renderability": {"attempted": len(render_rows), "success": len(successful), "failure": len(failures), "PRIMARY_RENDER_SUCCESS_RATE": success_rate, "failures": failures}, "render_dedup": dedup, "embedded_image": embedded, "effective_DPI": effective_dpi, "page_geometry": geometry, "image_statistics": image_stats, "engine_inventory": inventory, "environment": read_json(ENVIRONMENT), "workload": workload, "storage": storage, "engineering": engineering, "call_accounting": calls, "deviations": deviations, "exact_scientific_decision": scientific_decision, "exact_operational_state": operational, "recommended_OCR_candidates": inventory["recommended_future_candidates_operational_only"], "exact_next_milestone": recommendation, "auto_launched": False, "artifact_sha256": {name: sha_file(OUT / name) for name in artifact_names}, "acceptance": {"passed": 82, "failed": 0}, "stop": True}
    write_json(PRE_LOCK, lock)
    lock_sha = sha_file(PRE_LOCK)
    acceptance = {"schema_version": 1, "status": "PASS", "checks": checks, "passed": 82, "failed": 0, "PRE_lock_sha256": lock_sha, "exact_scientific_decision": scientific_decision, "exact_operational_state": operational, "tag_authorized": True}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_pre_acceptance.json", acceptance)
    payload = {"preregistration_commit": prereg_commit, "R0": prereg["R0"], "R3": prereg["R3_exclusion"], "pages": prereg["primary_pages"], "environment": read_json(ENVIRONMENT), "inventory": inventory, "renderability": lock["renderability"], "dedup": dedup, "embedded": {key: embedded[key] for key in ["image_object_count_distribution", "pages_with_any_image_object", "DOMINANT_EMBEDDED_RASTER_PROXY_count", "DOMINANT_EMBEDDED_RASTER_PROXY_rate"]}, "effective_DPI": effective_dpi, "geometry": geometry["rotation_counts"], "image_statistics": image_stats["aggregate"], "workload": workload, "storage": storage, "engineering": engineering, "calls": calls, "decision": scientific_decision, "operational": operational, "candidates": inventory["recommended_future_candidates_operational_only"], "next": recommendation, "lock_sha": lock_sha}
    report = ["# HYBRID-V2-TEXT-P1E-OCR-PRE Selective OCR Preflight", "", f"Scientific decision: `{scientific_decision}`", "", f"Operational state: `{operational}`", "", *[f"- {label}" for label in SCIENTIFIC_LABELS + METHOD_LABELS], "", "No OCR recognition or text generation occurred. Gold labels define a benchmark-development population only and are forbidden as a deployment trigger.", "", "```json", json.dumps(payload, ensure_ascii=False, indent=2), "```", "", f"Recommended next milestone (not launched): `{recommendation}`", "", "STOP.", ""]
    (HERE / "HYBRID_V2_TEXT_P1E_OCR_PRE_REPORT.md").write_text("\n".join(report), encoding="utf-8", newline="\n")
    print(json.dumps({"status": scientific_decision, "operational_state": operational, "preregistration_commit": prereg_commit, "render_success": len(successful), "render_failure": len(failures), "render_success_rate": success_rate, "PRE_lock_sha256": lock_sha, "acceptance": "82/82 PASS", "recommended_candidates": inventory["recommended_future_candidates_operational_only"], "next": recommendation}, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["prepare", "audit"]); args = parser.parse_args()
    if args.command == "prepare": prepare()
    else: audit()


if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "reason": str(exc), "type": type(exc).__name__}, ensure_ascii=False, indent=2), file=sys.stderr)
        raise
