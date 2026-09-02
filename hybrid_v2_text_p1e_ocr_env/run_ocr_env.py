from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
LINEAGE = BASE / "HYBRID_V2_TEXT_P1E_OCR_ENV_LINEAGE.json"
PREREG = BASE / "HYBRID_V2_TEXT_P1E_OCR_ENV_PREREGISTRATION.json"
INPUT = OUT / "hybrid_v2_text_p1e_ocr_env_input_verification.json"
SELECTION = OUT / "hybrid_v2_text_p1e_ocr_env_candidate_selection.json"
ORIGINAL_LOCK = OUT / "hybrid_v2_text_p1e_ocr_env_original_venv_lock.json"
SYNTHETIC = BASE / "synthetic"

START = "0b5130b4ae6a31d0c553e938ce1f74a70471b3e8"
BRANCH = "hybrid-v2-text-p1e-ocr-env-pinned-local"
HEAVY_ROOT = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env")
OCR_VENV = HEAVY_ROOT / ".venv_ocr"
MODEL_CACHE = HEAVY_ROOT / "paddlex_cache"
TESS_ROOT = HEAVY_ROOT / "Tesseract-OCR"
ORIGINAL_VENV = ROOT / "b0_bge_m3_test" / ".venv"

LOCKS = {
    "V1": (ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json", "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"),
    "P0": (ROOT / "hybrid_v2_text_p0/outputs/HYBRID_V2_TEXT_P0_AUDIT_LOCK.json", "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"),
    "P1C": (ROOT / "hybrid_v2_text_p1c/outputs/HYBRID_V2_TEXT_P1C_RESULT_LOCK.json", "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"),
    "P1A": (ROOT / "hybrid_v2_text_p1a/outputs/HYBRID_V2_TEXT_P1A_RESULT_LOCK.json", "6518a81527176d09c428112d1068ca35a4ac09fdbc500b9f65814f754d0ae966"),
    "P1E0": (ROOT / "hybrid_v2_text_p1e0/outputs/HYBRID_V2_TEXT_P1E0_AUDIT_LOCK.json", "8bcbaa55f579c85bdd15a91dd6a4b8246c767baaf51441d04d79992e70af0171"),
    "OCR_PRE": (ROOT / "hybrid_v2_text_p1e_ocr_pre/outputs/HYBRID_V2_TEXT_P1E_OCR_PRE_LOCK.json", "6fda3cdd7452aa17c989004e40a567999eff6b54ff43a304b63c3555908cd185"),
}

SCIENTIFIC_LABELS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION",
    "EVIDENCE_LABEL_GUIDED_OCR_DEVELOPMENT",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
    "SELECTIVE_OFFLINE_INGESTION_STUDY",
    "OCR_ENVIRONMENT_ENGINEERING_ONLY",
    "NO_BENCHMARK_OCR",
    "NO_QA_OUTCOME_USE",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(*args: str) -> str:
    return subprocess.check_output(list(args), cwd=ROOT, text=True, encoding="utf-8", errors="replace").strip()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def package_freeze(python: Path) -> list[str]:
    rows = [line.strip() for line in subprocess.check_output([str(python), "-m", "pip", "freeze", "--all"], text=True, encoding="utf-8", errors="replace").splitlines() if line.strip()]
    # The editable project line reflects the current Git HEAD even when no file
    # in the environment changed, so exclude only that repository-derived line.
    return sorted(line for line in rows if not (line.startswith("-e git+") and "LuanVan.git@" in line))


def original_venv_identity() -> dict[str, Any]:
    python = ORIGINAL_VENV / "Scripts/python.exe"
    cfg = ORIGINAL_VENV / "pyvenv.cfg"
    freeze = package_freeze(python)
    return {
        "path": str(ORIGINAL_VENV),
        "python_sha256": sha(python),
        "pyvenv_cfg_sha256": sha(cfg),
        "pip_freeze": freeze,
        "pip_freeze_sha256": canonical_sha(freeze),
    }


def verify_frozen() -> dict[str, Any]:
    actual = {}
    for name, (path, expected) in LOCKS.items():
        actual[name] = {"path": str(path.relative_to(ROOT)), "expected_sha256": expected, "actual_sha256": sha(path), "pass": sha(path) == expected}
    prior = ["hybrid_v1_opt2", "hybrid_v2_text_p0", "hybrid_v2_text_p1c", "hybrid_v2_text_p1a", "hybrid_v2_text_p1e0", "hybrid_v2_text_p1e_ocr_pre"]
    changed = run("git", "diff", "--name-only", START, "--", *prior).splitlines()
    return {"locks": actual, "all_lock_hashes_pass": all(row["pass"] for row in actual.values()), "previous_artifact_changes": changed, "previous_artifacts_unchanged": not changed}


def prepare() -> None:
    require(run("git", "rev-parse", "HEAD") == START, "Must prepare from exact OCR-PRE final commit")
    require(run("git", "branch", "--show-current") == BRANCH, "Wrong isolated branch")
    require(not PREREG.exists(), "Preregistration already exists")
    frozen = verify_frozen()
    require(frozen["all_lock_hashes_pass"] and frozen["previous_artifacts_unchanged"], "Frozen lineage verification failed")
    disk = shutil.disk_usage(HEAVY_ROOT.anchor)
    original = original_venv_identity()
    write_json(ORIGINAL_LOCK, original)
    input_verification = {
        "schema_version": 1,
        "status": "PASS",
        "created_utc": now(),
        "parent_commit": START,
        "branch": BRANCH,
        "frozen_verification": frozen,
        "OCR_PRE_population_reference_only": {"R0_samples": 198, "sample_page_instances": 441, "unique_document_pages": 369, "exact_render_unique_pages": 366, "R3_excluded": 8},
        "heavy_storage": {"root": str(HEAVY_ROOT), "drive": HEAVY_ROOT.anchor, "free_bytes_before_setup": disk.free, "total_bytes": disk.total},
        "benchmark_files_opened_for_OCR": 0,
    }
    write_json(INPUT, input_verification)
    selection = {
        "schema_version": 1,
        "status": "OPERATIONAL_SELECTION_FROZEN_NO_QUALITY_USE",
        "created_utc": now(),
        "maximum_engines": 2,
        "OCR_A": {
            "engine": "PaddleOCR",
            "paddleocr_version": "3.7.0",
            "paddlepaddle_gpu_version": "3.3.1",
            "wheel_channel": "https://www.paddlepaddle.org.cn/packages/stable/cu126/",
            "device_intent": "gpu:0",
            "language": "en",
            "ocr_version": "PP-OCRv5",
            "rationale": ["official Windows-compatible CUDA 12.6 wheel available for Python 3.10", "driver 560.94 exceeds documented Windows CUDA 12.6 minimum 550.54.14", "local model directories and explicit GPU device are supported", "isolated pinning and offline cache verification are possible"],
        },
        "OCR_B": {"engine": "Tesseract", "version": "5.4.0.20240606", "pytesseract_version": "0.3.13", "language": "eng", "execution": "CPU", "config": "--oem 3 --psm 3", "rationale": "simple independent executable baseline"},
        "rejected_modern_alternative": {"engine": "EasyOCR", "reason": "PaddleOCR satisfies the preregistered preferred operational order; installing a second modern framework would violate the no-framework-zoo rule"},
        "quality_evidence_used": False,
        "benchmark_pages_used": 0,
        "official_references": ["https://www.paddleocr.ai/latest/en/version3.x/paddlepaddle_installation.html", "https://www.paddleocr.ai/main/en/version3.x/installation.html", "https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html", "https://github.com/tesseract-ocr/tessdoc/blob/main/Installation.md"],
    }
    write_json(SELECTION, selection)
    prereg = {
        "schema_version": 1,
        "status": "HYBRID_V2_TEXT_P1E_OCR_ENV_PREREGISTERED_BEFORE_INSTALLATION",
        "created_utc": now(),
        "scientific_labels": SCIENTIFIC_LABELS,
        "lineage": json.loads(LINEAGE.read_text(encoding="utf-8")),
        "input_verification_sha256": sha(INPUT),
        "candidate_selection_sha256": sha(SELECTION),
        "original_venv_lock_sha256": sha(ORIGINAL_LOCK),
        "isolation": {"OCR_environment": str(OCR_VENV), "model_cache": str(MODEL_CACHE), "tesseract_root": str(TESS_ROOT), "original_environment": str(ORIGINAL_VENV), "original_environment_mutation_allowed": False},
        "engines": selection,
        "network_setup_allowlist": ["official Python package repositories", "official PaddlePaddle CUDA 12.6 wheel channel", "official PaddleOCR/PaddleX model asset hosts", "winget source for UB-Mannheim Tesseract package"],
        "network_forbidden": ["remote inference", "cloud OCR", "OpenAI", "dataset upload", "PDF upload", "benchmark image upload", "third-party OCR API"],
        "synthetic_contract": {"font": r"C:\Windows\Fonts\arial.ttf", "canvas": [1600, 600], "background": "white", "foreground": "black", "strings": ["HYBRID OCR TEST 2026", "Revenue 12.5 million", "Growth 8.3%", "Table A-17"], "low_resolution_scale": 0.32, "upscale_to_original_canvas": True, "resampling": "Pillow LANCZOS downsample then BICUBIC upscale", "quality_selection": False},
        "smoke_calls": {"per_engine_online": 2, "per_engine_offline": 2, "images": ["normal", "96_DPI_equivalent"], "purpose": "execution only"},
        "offline_verification": {"network_socket_block": True, "local_model_paths_or_cache_only": True, "PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK": "True"},
        "GPU_verification": {"claim_requires": ["CUDA visible", "paddle compiled with CUDA", "selected device gpu:0", "successful inference", "peak allocator measurement if API available"]},
        "future_reference_not_executed": {"R0_samples": 198, "unique_document_pages": 369, "exact_render_unique_pages": 366, "R3_excluded": 8, "canonical_render": "PyMuPDF 1.25.3 full-page 300-DPI RGB alpha=false", "source_DPI_limitation": "dominant-raster subset median approximately 96 DPI"},
        "success_gate": {"isolated_environment": True, "at_least_one_engine_installed": True, "at_least_one_fully_local_asset_set": True, "at_least_one_offline_synthetic_pass": True, "MMLongBench_OCR_calls": 0, "required_hashes": True},
        "decisions": {"ready": "TEXT_A3_V2_P1E_OCR_ENV_READY", "failed": "TEXT_A3_V2_P1E_OCR_ENV_SETUP_FAILED", "two": "OCR_ENV_TWO_ENGINE_READY", "one": "OCR_ENV_ONE_ENGINE_READY", "none": "OCR_ENV_NOT_READY"},
        "next": {"ready": "TEXT-A3-V2-P1E-OCR-1 — SELECTIVE LOCAL OCR EXTRACTION SHOOTOUT", "failed": "TEXT-A3-V2-P1E-OCR-ENV-DEBUG — LOCAL OCR ENVIRONMENT FAILURE ANALYSIS", "auto_launch": False},
        "firewall": {"MMLongBench_OCR_calls": 0, "MMLongBench_OCR_text_outputs": 0, "OpenAI": 0, "GPT": 0, "Qwen": 0, "Ollama": 0, "BGE": 0, "ColPali": 0, "QA_outcomes": 0, "answer_string_analysis": 0, "benchmark_pages_for_smoke": 0, "quality_selection": 0, "preprocessing_search": 0, "DPI_search": 0, "OCR_parameter_tuning": 0},
        "analysis_script_sha256": sha(Path(__file__)),
    }
    prereg["preregistration_content_sha256"] = canonical_sha(prereg)
    write_json(PREREG, prereg)
    print(json.dumps({"status": "PREREGISTRATION_READY", "OCR_A": "PaddleOCR 3.7.0 + PaddlePaddle GPU 3.3.1 cu126", "OCR_B": "Tesseract 5.4.0.20240606", "heavy_root": str(HEAVY_ROOT), "free_GiB": disk.free / 1024**3}, indent=2))


def generate_synthetic() -> None:
    from PIL import Image, ImageDraw, ImageFont
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    font_path = Path(r"C:\Windows\Fonts\arial.ttf")
    require(font_path.is_file(), "Pinned system font missing")
    image = Image.new("RGB", (1600, 600), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 64)
    for index, line in enumerate(["HYBRID OCR TEST 2026", "Revenue 12.5 million", "Growth 8.3%", "Table A-17"]):
        draw.text((80, 55 + index * 125), line, fill="black", font=font)
    normal = SYNTHETIC / "synthetic_normal.png"
    low = SYNTHETIC / "synthetic_96dpi_equivalent_upscaled.png"
    image.save(normal, format="PNG", optimize=False)
    tiny = image.resize((512, 192), Image.Resampling.LANCZOS)
    tiny.resize((1600, 600), Image.Resampling.BICUBIC).save(low, format="PNG", optimize=False)
    manifest = {"schema_version": 1, "status": "DETERMINISTIC_SYNTHETIC_ONLY", "font_path": str(font_path), "font_sha256": sha(font_path), "normal": {"path": str(normal), "sha256": sha(normal), "size": list(image.size)}, "low_96_DPI_equivalent": {"path": str(low), "sha256": sha(low), "downsample_size": [512, 192], "upscaled_size": [1600, 600]}, "strings": ["HYBRID OCR TEST 2026", "Revenue 12.5 million", "Growth 8.3%", "Table A-17"], "benchmark_data": False, "quality_tuning": False}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_synthetic_manifest.json", manifest)
    print(json.dumps(manifest, indent=2))


def verify_original() -> None:
    before = json.loads(ORIGINAL_LOCK.read_text(encoding="utf-8"))
    after = original_venv_identity()
    require(before == after, "Original BGE/Qwen environment drifted")
    print(json.dumps({"status": "ORIGINAL_VENV_UNCHANGED", "pip_freeze_sha256": after["pip_freeze_sha256"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "synthetic", "verify-original"])
    args = parser.parse_args()
    {"prepare": prepare, "synthetic": generate_synthetic, "verify-original": verify_original}[args.command]()
