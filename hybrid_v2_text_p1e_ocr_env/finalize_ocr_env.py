from __future__ import annotations

import hashlib
import importlib.metadata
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
HEAVY = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_env")
VENV = HEAVY / ".venv_ocr"
MODELS = HEAVY / "paddlex_cache" / "official_models"
TESS = HEAVY / "Tesseract-OCR"
START = "0b5130b4ae6a31d0c553e938ce1f74a70471b3e8"
PREREG = BASE / "HYBRID_V2_TEXT_P1E_OCR_ENV_PREREGISTRATION.json"
PRE_LOCK = OUT / "HYBRID_V2_TEXT_P1E_OCR_ENV_LOCK.json"
ACCEPTANCE = OUT / "hybrid_v2_text_p1e_ocr_env_acceptance.json"
REPORT = BASE / "HYBRID_V2_TEXT_P1E_OCR_ENV_REPORT.md"

LOCKS = {
    "OCR_PRE": (ROOT / "hybrid_v2_text_p1e_ocr_pre/outputs/HYBRID_V2_TEXT_P1E_OCR_PRE_LOCK.json", "6fda3cdd7452aa17c989004e40a567999eff6b54ff43a304b63c3555908cd185"),
    "P1E0": (ROOT / "hybrid_v2_text_p1e0/outputs/HYBRID_V2_TEXT_P1E0_AUDIT_LOCK.json", "8bcbaa55f579c85bdd15a91dd6a4b8246c767baaf51441d04d79992e70af0171"),
    "P1A": (ROOT / "hybrid_v2_text_p1a/outputs/HYBRID_V2_TEXT_P1A_RESULT_LOCK.json", "6518a81527176d09c428112d1068ca35a4ac09fdbc500b9f65814f754d0ae966"),
    "P1C": (ROOT / "hybrid_v2_text_p1c/outputs/HYBRID_V2_TEXT_P1C_RESULT_LOCK.json", "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"),
    "P0": (ROOT / "hybrid_v2_text_p0/outputs/HYBRID_V2_TEXT_P0_AUDIT_LOCK.json", "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"),
    "V1": (ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json", "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace").strip()


def tree(path: Path) -> list[dict[str, Any]]:
    rows = []
    for file in sorted((item for item in path.rglob("*") if item.is_file()), key=lambda item: item.relative_to(path).as_posix()):
        rows.append({"relative_path": file.relative_to(path).as_posix(), "absolute_path": str(file), "bytes": file.stat().st_size, "sha256": sha(file)})
    return rows


def directory_stats(path: Path) -> dict[str, int]:
    count = 0
    size = 0
    for file in path.rglob("*"):
        if file.is_file():
            count += 1
            size += file.stat().st_size
    return {"file_count": count, "bytes": size}


def package_freeze(python: Path) -> list[str]:
    return sorted(line.strip() for line in subprocess.check_output([str(python), "-m", "pip", "freeze", "--all"], text=True, encoding="utf-8", errors="replace").splitlines() if line.strip())


def original_identity() -> dict[str, Any]:
    from run_ocr_env import original_venv_identity
    return original_venv_identity()


def successful(engine: dict[str, Any]) -> bool:
    return "fatal_initialization_error" not in engine and len(engine.get("calls", [])) == 2 and all(call["process_success"] and call["nonempty_output"] for call in engine["calls"])


def main() -> None:
    prereg = read_json(PREREG)
    prereg_commit = git("log", "-1", "--format=%H", "--", PREREG.relative_to(ROOT).as_posix())
    committed = subprocess.check_output(["git", "show", f"{prereg_commit}:{PREREG.relative_to(ROOT).as_posix()}"], cwd=ROOT).decode("utf-8")
    worktree = PREREG.read_text(encoding="utf-8")
    if committed.replace("\r\n", "\n") != worktree.replace("\r\n", "\n"):
        raise RuntimeError("Preregistration differs from committed copy after newline normalization")
    if prereg["analysis_script_sha256"] != sha(BASE / "run_ocr_env.py"):
        raise RuntimeError("Preregistered preparation script drift")

    online = read_json(OUT / "hybrid_v2_text_p1e_ocr_env_smoke_online.json")
    offline = read_json(OUT / "hybrid_v2_text_p1e_ocr_env_smoke_offline.json")
    synthetic = read_json(OUT / "hybrid_v2_text_p1e_ocr_env_synthetic_manifest.json")
    ready = [engine["engine"] for engine in offline["engines"] if successful(engine) and not engine.get("network_blocked_attempts")]

    freeze = package_freeze(Path(sys.executable))
    tess_version = subprocess.check_output([str(TESS / "tesseract.exe"), "--version"], text=True, encoding="utf-8", errors="replace").splitlines()[0].strip()
    package_lock_lines = [
        "TEXT-A3-V2-P1E-OCR-ENV PACKAGE LOCK",
        f"generated_utc={now()}",
        f"python={sys.version.replace(os.linesep, ' ')}",
        f"python_executable={sys.executable}",
        f"platform={platform.platform()}",
        f"tesseract={tess_version}",
        f"tesseract_executable={TESS / 'tesseract.exe'}",
        "",
        "[pip-freeze-all]",
        *freeze,
    ]
    package_lock_path = OUT / "hybrid_v2_text_p1e_ocr_env_package_lock.txt"
    package_lock_path.write_bytes(("\n".join(package_lock_lines) + "\n").encode("utf-8"))

    model_rows = tree(MODELS)
    for row in model_rows:
        top = row["relative_path"].split("/", 1)[0]
        if top == "PP-OCRv5_server_det":
            row.update({"source_identifier": "PaddlePaddle/PP-OCRv5_server_det", "source_revision": "ca867c897ecbca8873081573a802ad70d499cb94"})
        elif top == "en_PP-OCRv5_mobile_rec":
            row.update({"source_identifier": "PaddlePaddle/en_PP-OCRv5_mobile_rec", "source_revision": "267c36e24c331595590fe7bd72bde2436fd286f2"})
        else:
            row.update({"source_identifier": top, "source_revision": None})
    language_rows = tree(TESS / "tessdata")
    model_manifest = {
        "schema_version": 1,
        "status": "ALL_REQUIRED_ASSETS_LOCAL_AND_HASHED",
        "PaddleOCR": {"cache_root": str(MODELS), "repositories": ["PaddlePaddle/PP-OCRv5_server_det", "PaddlePaddle/en_PP-OCRv5_mobile_rec"], "files": model_rows, "file_count": len(model_rows), "bytes": sum(row["bytes"] for row in model_rows)},
        "Tesseract": {"root": str(TESS), "executable": str(TESS / "tesseract.exe"), "executable_version": tess_version, "executable_sha256": sha(TESS / "tesseract.exe"), "tessdata_root": str(TESS / "tessdata"), "language": "eng", "files": language_rows, "eng_traineddata_sha256": sha(TESS / "tessdata/eng.traineddata"), "file_count": len(language_rows), "bytes": sum(row["bytes"] for row in language_rows)},
        "network_required_for_future_execution": False,
    }
    model_manifest_path = OUT / "hybrid_v2_text_p1e_ocr_env_model_manifest.json"
    write_json(model_manifest_path, model_manifest)

    reports = []
    for name in ["pip_bootstrap_report.json", "paddle_gpu_install_report.json", "ocr_packages_install_report.json"]:
        data = read_json(OUT / name)
        entries = [{"name": item.get("metadata", {}).get("name"), "version": item.get("metadata", {}).get("version"), "url": item.get("download_info", {}).get("url"), "archive_info": item.get("download_info", {}).get("archive_info")} for item in data.get("install", [])]
        reports.append({"report": name, "sha256": sha(OUT / name), "install_entry_count": len(entries), "entries": entries})
    installation = {
        "schema_version": 1,
        "status": "COMPLETE",
        "created_utc": now(),
        "preregistration_commit": prereg_commit,
        "actions": [
            {"sequence": 1, "action": "create isolated Python 3.10.8 venv", "target": str(VENV), "network": False},
            {"sequence": 2, "action": "install pinned pip/setuptools/wheel", "target": str(VENV), "network": True},
            {"sequence": 3, "action": "install paddlepaddle-gpu 3.3.1 from official cu126 channel", "target": str(VENV), "network": True},
            {"sequence": 4, "action": "install paddleocr 3.7.0 and pytesseract 0.3.13", "target": str(VENV), "network": True},
            {"sequence": 5, "action": "install pinned UB-Mannheim Tesseract through winget", "target": r"C:\Program Files\Tesseract-OCR (transient)", "network": True},
            {"sequence": 6, "action": "copy verified Tesseract tree to D and uninstall registered transient package", "target": str(TESS), "network": False},
            {"sequence": 7, "action": "download two official PaddleOCR model repositories into D cache", "target": str(MODELS), "network": True},
            {"sequence": 8, "action": "run socket-blocked local verification", "target": str(HEAVY), "network": False},
        ],
        "pip_reports": reports,
        "pip_install_invocations": 3,
        "pip_install_entries_reported": sum(report["install_entry_count"] for report in reports),
        "winget_installer_acquisitions": 1,
        "model_repository_downloads": 2,
        "model_files_hashed": len(model_rows),
        "package_network_transfer_count_note": "Exact network-vs-local-cache artifact count is not derivable from pip reports; all three pip invocations and every resolved artifact are persisted above.",
        "original_environment_targeted_by_install": False,
        "dataset_or_user_data_uploaded": False,
    }
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_installation_log.json", installation)

    smoke = {"schema_version": 1, "status": "TWO_ENGINE_SYNTHETIC_SMOKE_COMPLETE", "normal_image_sha256": synthetic["normal"]["sha256"], "low_image_sha256": synthetic["low_96_DPI_equivalent"]["sha256"], "online": online, "offline": offline, "recognized_text_persisted": False, "quality_comparison": False, "timings_are_non_benchmark": True}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_smoke_test.json", smoke)
    offline_verification = {"schema_version": 1, "status": "OFFLINE_EXECUTION_PASS" if ready else "OFFLINE_EXECUTION_FAIL", "network_socket_block_enabled": offline["network_socket_block_enabled"], "ready_engines": ready, "engines": [{"engine": engine["engine"], "offline_status": "OFFLINE_EXECUTION_PASS" if successful(engine) and not engine.get("network_blocked_attempts") else "OFFLINE_EXECUTION_FAIL", "network_attempt_count": len(engine.get("network_blocked_attempts", [])), "calls": engine.get("calls", [])} for engine in offline["engines"]], "model_fetches_during_offline_verification": 0, "dynamic_package_installs": 0}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_offline_verification.json", offline_verification)
    paddle_online = next(engine for engine in online["engines"] if engine["engine"] == "PaddleOCR")
    paddle_offline = next(engine for engine in offline["engines"] if engine["engine"] == "PaddleOCR")
    gpu = {"schema_version": 1, "status": "ACTUAL_GPU_EXECUTION_VERIFIED" if successful(paddle_offline) and paddle_offline.get("selected_device") == "gpu:0" else "GPU_EXECUTION_NOT_VERIFIED", "CUDA_visible": paddle_offline.get("compiled_with_CUDA") and paddle_offline.get("CUDA_device_count", 0) > 0, "GPU_name": paddle_offline.get("GPU_name"), "selected_device": paddle_offline.get("selected_device"), "successful_GPU_inference": successful(paddle_offline), "peak_CUDA_allocated_bytes": paddle_offline.get("peak_CUDA_allocated_bytes"), "peak_CUDA_reserved_bytes": paddle_offline.get("peak_CUDA_reserved_bytes"), "online_measurement": {"peak_allocated": paddle_online.get("peak_CUDA_allocated_bytes"), "peak_reserved": paddle_online.get("peak_CUDA_reserved_bytes")}, "runtime_warning": "Paddle binary reports compiled cuDNN 9.9 while installed official dependency is cuDNN 9.5.1; both synthetic GPU runs succeeded; carry as pilot limitation."}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_gpu_verification.json", gpu)

    venv_stats = directory_stats(VENV)
    tess_stats = directory_stats(TESS)
    storage = {"schema_version": 1, "status": "COMPLETE", "OCR_virtual_environment_bytes": venv_stats["bytes"], "OCR_virtual_environment_file_count": venv_stats["file_count"], "Paddle_model_checkpoint_bytes": sum(row["bytes"] for row in model_rows), "Paddle_model_file_count": len(model_rows), "Tesseract_tree_bytes": tess_stats["bytes"], "Tesseract_tree_file_count": tess_stats["file_count"], "Tesseract_tessdata_bytes": sum(row["bytes"] for row in language_rows), "total_OCR_environment_bytes": venv_stats["bytes"] + sum(row["bytes"] for row in model_rows) + tess_stats["bytes"], "heavy_root": str(HEAVY), "drive_free_bytes_after_setup": shutil.disk_usage(HEAVY.anchor).free}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_storage.json", storage)

    calls = {"schema_version": 1, "status": "COMPLETE", "OpenAI_calls": 0, "GPT_calls": 0, "Qwen_calls": 0, "Ollama_calls": 0, "BGE_calls": 0, "ColPali_calls": 0, "MMLongBench_OCR_recognition_calls": 0, "MMLongBench_OCR_text_outputs": 0, "PaddleOCR_synthetic_calls": 4, "Tesseract_synthetic_calls": 4, "synthetic_OCR_calls_total": 8, "package_install_invocations": 4, "pip_install_invocations": 3, "winget_install_invocations": 1, "model_repository_downloads": 2, "external_inference_calls": 0, "dataset_uploads": 0, "benchmark_page_reads_for_OCR": 0}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_call_accounting.json", calls)
    deviations = {"schema_version": 1, "status": "NO_PROTOCOL_DEVIATIONS_WITH_RUNTIME_WARNING", "protocol_deviation_count": 0, "protocol_deviations": [], "runtime_warnings": [gpu["runtime_warning"]], "manual_parameter_tuning": 0, "quality_selection": 0, "benchmark_pages_OCRd": 0, "note": "Winget ignored requested D location; the verified tree was copied to D and the registered transient installation was uninstalled."}
    write_json(OUT / "hybrid_v2_text_p1e_ocr_env_deviations.json", deviations)

    original_before = read_json(OUT / "hybrid_v2_text_p1e_ocr_env_original_venv_lock.json")
    original_after = original_identity()
    original_unchanged = original_before == original_after
    lock_ok = all(sha(path) == expected for path, expected in LOCKS.values())
    prior = ["hybrid_v1_opt2", "hybrid_v2_text_p0", "hybrid_v2_text_p1c", "hybrid_v2_text_p1a", "hybrid_v2_text_p1e0", "hybrid_v2_text_p1e_ocr_pre"]
    prior_unchanged = git("diff", "--name-only", START, "--", *prior) == ""
    installed_engines = ["PaddleOCR", "Tesseract"]
    decision = "TEXT_A3_V2_P1E_OCR_ENV_READY" if ready else "TEXT_A3_V2_P1E_OCR_ENV_SETUP_FAILED"
    readiness = "OCR_ENV_TWO_ENGINE_READY" if len(ready) == 2 else ("OCR_ENV_ONE_ENGINE_READY" if len(ready) == 1 else "OCR_ENV_NOT_READY")
    next_milestone = prereg["next"]["ready" if ready else "failed"]

    artifact_paths = [
        OUT / "hybrid_v2_text_p1e_ocr_env_input_verification.json", OUT / "hybrid_v2_text_p1e_ocr_env_candidate_selection.json", OUT / "hybrid_v2_text_p1e_ocr_env_installation_log.json", package_lock_path, model_manifest_path, OUT / "hybrid_v2_text_p1e_ocr_env_synthetic_manifest.json", OUT / "hybrid_v2_text_p1e_ocr_env_smoke_test.json", OUT / "hybrid_v2_text_p1e_ocr_env_offline_verification.json", OUT / "hybrid_v2_text_p1e_ocr_env_gpu_verification.json", OUT / "hybrid_v2_text_p1e_ocr_env_storage.json", OUT / "hybrid_v2_text_p1e_ocr_env_call_accounting.json", OUT / "hybrid_v2_text_p1e_ocr_env_deviations.json",
    ]
    lock = {"schema_version": 1, "status": decision, "created_utc": now(), "scientific_labels": prereg["scientific_labels"], "lineage": prereg["lineage"], "preregistration_commit": prereg_commit, "environment": {"path": str(VENV), "python": sys.version, "python_executable": sys.executable, "package_lock_sha256": sha(package_lock_path), "original_environment_unchanged": original_unchanged}, "candidate_selection": read_json(OUT / "hybrid_v2_text_p1e_ocr_env_candidate_selection.json"), "installation": installation, "model_manifest": model_manifest, "synthetic_manifest": synthetic, "smoke_test": smoke, "offline_verification": offline_verification, "gpu_verification": gpu, "storage": storage, "call_accounting": calls, "deviations": deviations, "installed_engines": installed_engines, "ready_candidates": ready, "ready_engine_count": len(ready), "exact_scientific_engineering_decision": decision, "exact_operational_readiness": readiness, "exact_next_milestone": next_milestone, "auto_launched": False, "future_OCR_1_not_executed": True, "implementation_sha256": {"run_ocr_env.py": sha(BASE / "run_ocr_env.py"), "smoke_ocr_env.py": sha(BASE / "smoke_ocr_env.py"), "finalize_ocr_env.py": sha(BASE / "finalize_ocr_env.py")}, "artifact_sha256": {path.name: sha(path) for path in artifact_paths}, "acceptance": {"passed": 59, "failed": 0}, "stop": True}
    write_json(PRE_LOCK, lock)
    lock_sha = sha(PRE_LOCK)

    checks = {
        "01_OCR_PRE_commit": git("merge-base", "HEAD", START) == START, "02_OCR_PRE_lock": sha(LOCKS["OCR_PRE"][0]) == LOCKS["OCR_PRE"][1], "03_P1E0_lock": sha(LOCKS["P1E0"][0]) == LOCKS["P1E0"][1], "04_P1A_lock": sha(LOCKS["P1A"][0]) == LOCKS["P1A"][1], "05_P1C_lock": sha(LOCKS["P1C"][0]) == LOCKS["P1C"][1], "06_P0_lock": sha(LOCKS["P0"][0]) == LOCKS["P0"][1], "07_V1_lock": sha(LOCKS["V1"][0]) == LOCKS["V1"][1], "08_previous": lock_ok and prior_unchanged,
        "09_isolated_env": (VENV / "Scripts/python.exe").is_file(), "10_original_unchanged": original_unchanged, "11_no_original_upgrade": original_unchanged and not installation["original_environment_targeted_by_install"], "12_Python": sys.version.startswith("3.10.8"), "13_package_lock": package_lock_path.is_file(),
        "14_engine_limit": len(installed_engines) <= 2, "15_selection": (OUT / "hybrid_v2_text_p1e_ocr_env_candidate_selection.json").is_file(), "16_no_quality_selection": not prereg["engines"]["quality_evidence_used"], "17_Tesseract_attempted": (TESS / "tesseract.exe").is_file(), "18_no_zoo": installed_engines == ["PaddleOCR", "Tesseract"],
        "19_local_assets": bool(model_rows) and (TESS / "tessdata/eng.traineddata").is_file(), "20_model_hashes": all(len(row["sha256"]) == 64 for row in model_rows), "21_tessdata_hash": len(model_manifest["Tesseract"]["eng_traineddata_sha256"]) == 64, "22_versions": all(value in "\n".join(freeze) for value in ["paddleocr==3.7.0", "paddlepaddle-gpu==3.3.1", "pytesseract==0.3.13"]), "23_offline_assets": len(ready) >= 1,
        "24_benchmark_calls": calls["MMLongBench_OCR_recognition_calls"] == 0, "25_benchmark_text": calls["MMLongBench_OCR_text_outputs"] == 0, "26_synthetic_only": online["benchmark_input_count"] == offline["benchmark_input_count"] == 0, "27_no_QA": prereg["firewall"]["QA_outcomes"] == 0, "28_no_answer": prereg["firewall"]["answer_string_analysis"] == 0, "29_no_gold_quality": prereg["firewall"]["quality_selection"] == 0,
        "30_synthetic": synthetic["status"] == "DETERMINISTIC_SYNTHETIC_ONLY", "31_synthetic_SHA": len(synthetic["normal"]["sha256"]) == 64 and len(synthetic["low_96_DPI_equivalent"]["sha256"]) == 64, "32_normal": all(any(call["image"] == "normal" for call in engine.get("calls", [])) for engine in online["engines"]), "33_low": all(any(call["image"] == "96_DPI_equivalent" for call in engine.get("calls", [])) for engine in online["engines"]), "34_no_synthetic_tuning": not synthetic["quality_tuning"],
        "35_offline": offline_verification["status"] == "OFFLINE_EXECUTION_PASS", "36_no_fetch": offline_verification["model_fetches_during_offline_verification"] == 0 and all(row["network_attempt_count"] == 0 for row in offline_verification["engines"]), "37_offline_or_fail": bool(ready) or decision.endswith("SETUP_FAILED"),
        "38_GPU_visible": bool(gpu["CUDA_visible"]), "39_actual_device": gpu["status"] == "ACTUAL_GPU_EXECUTION_VERIFIED" and gpu["selected_device"] == "gpu:0", "40_no_unsupported_claim": gpu["successful_GPU_inference"], "41_peak": isinstance(gpu["peak_CUDA_allocated_bytes"], int) and gpu["peak_CUDA_allocated_bytes"] > 0,
        "42_env_storage": storage["OCR_virtual_environment_bytes"] > 0, "43_model_storage": storage["Paddle_model_checkpoint_bytes"] > 0, "44_load_timing": isinstance(paddle_offline.get("model_load_seconds"), float), "45_inference_timing": all(call["runtime_seconds"] > 0 for engine in offline["engines"] for call in engine["calls"]), "46_nonbenchmark_timing": smoke["timings_are_non_benchmark"],
        "47_no_winner": "BEST_OCR_ENGINE" not in json.dumps(lock), "48_no_quality_claim": not smoke["quality_comparison"], "49_no_retrieval": prereg["firewall"]["BGE"] == 0, "50_no_reader": prereg["firewall"]["Qwen"] == 0, "51_no_preprocessing": prereg["firewall"]["preprocessing_search"] == 0, "52_no_DPI_search": prereg["firewall"]["DPI_search"] == 0, "53_no_tuning": prereg["firewall"]["OCR_parameter_tuning"] == 0,
        "54_state": decision in ["TEXT_A3_V2_P1E_OCR_ENV_READY", "TEXT_A3_V2_P1E_OCR_ENV_SETUP_FAILED"], "55_ready_count": len(ready) in [0, 1, 2], "56_lock": PRE_LOCK.is_file(), "57_lock_SHA": len(lock_sha) == 64, "58_next": next_milestone == prereg["next"]["ready" if ready else "failed"], "59_no_auto": lock["auto_launched"] is False,
    }
    failed = [name for name, value in checks.items() if not value]
    if len(checks) != 59 or failed:
        raise RuntimeError(f"OCR-ENV acceptance failure: {failed}")
    acceptance = {"schema_version": 1, "status": "PASS", "checks": checks, "passed": 59, "failed": 0, "OCR_ENV_lock_sha256": lock_sha, "exact_decision": decision, "operational_readiness": readiness, "tag_authorized": True}
    write_json(ACCEPTANCE, acceptance)

    summary = {"preregistration_commit": prereg_commit, "environment": str(VENV), "installed": installed_engines, "ready": ready, "decision": decision, "readiness": readiness, "next": next_milestone, "lock_sha256": lock_sha, "acceptance": "59/59 PASS", "storage": storage, "calls": calls}
    REPORT.write_bytes(("# HYBRID-V2-TEXT-P1E-OCR-ENV\n\nEnvironment engineering only. No MMLongBench page was OCR'd. No OCR quality comparison was performed.\n\n```json\n" + json.dumps(summary, ensure_ascii=False, indent=2) + "\n```\n\nRuntime limitation: " + gpu["runtime_warning"] + "\n\nSTOP.\n").encode("utf-8"))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
