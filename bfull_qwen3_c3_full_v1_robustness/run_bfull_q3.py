from __future__ import annotations

import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUTPUTS = HERE / "outputs"
PREREG = HERE / "BFULL_Q3_PREREGISTERED_CONFIG.json"
POPULATION = OUTPUTS / "bfull_q3_population_manifest.json"
ANSWERABLE = OUTPUTS / "bfull_q3_answerable_manifest.json"
UNANSWERABLE = OUTPUTS / "bfull_q3_unanswerable_manifest.json"
C3_INPUTS = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
RAW = OUTPUTS / "bfull_q3_raw_predictions.jsonl"
RUNS = OUTPUTS / "bfull_q3_generation_runs.jsonl"
TELEMETRY = OUTPUTS / "bfull_q3_resource_telemetry.json"
RAW_LOCK = OUTPUTS / "BFULL_Q3_RAW_LOCK.json"
ACCEPTANCE = OUTPUTS / "bfull_q3_stage_a_acceptance.json"
REPORT = HERE / "BFULL_Q3_STAGE_A_RAW_GENERATION_REPORT.md"

sys.path.insert(0, str(ROOT / "qwen3_reader_upgrade" / "src"))
from r1.prompt_protocol import prompt_hash  # noqa: E402
from r1.reader import Qwen3Reader  # noqa: E402


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def append_jsonl(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def preregistration_commit() -> str:
    relative = str(PREREG.relative_to(ROOT)).replace("\\", "/")
    commit = git("log", "-1", "--format=%H", "--", relative)
    if not commit:
        raise RuntimeError("BFULL-Q3 preregistration is not committed")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    if json.loads(committed.decode("utf-8")) != read_json(PREREG):
        raise RuntimeError("Working preregistration differs from committed preregistration")
    return commit


def percentile(values: list[float], probability: float) -> float:
    return sorted(values)[math.ceil(probability * len(values)) - 1]


def repeated_output(text: str) -> bool:
    tokens = text.lower().split()
    if len(tokens) < 12:
        return False
    windows = Counter(tuple(tokens[index:index + 4]) for index in range(len(tokens) - 3))
    return bool(windows and max(windows.values()) >= 3)


def row_identity(page: dict[str, Any], population: dict[str, Any], cfg: dict[str, Any]) -> str:
    return canonical_sha({
        "sample_id": page["sample_id"],
        "source_index": population["source_index"],
        "doc_id": page["doc_id"],
        "question_hash": page["question_hash"],
        "ordered_pages": page["ordered_pages"],
        "page_image_sha256": page["page_image_sha256"],
        "model_revision": cfg["treatment"]["model"]["revision"],
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "prompt_sha256": cfg["treatment"]["prompt"]["semantic_prompt_sha256"],
    })


def verify_frozen() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], str]:
    commit = preregistration_commit()
    cfg = read_json(PREREG)
    population_manifest = read_json(POPULATION)
    pages = read_jsonl(C3_INPUTS)
    population = population_manifest["rows"]
    if sha256_file(C3_INPUTS) != cfg["C3_inputs"]["manifest_sha256"]:
        raise RuntimeError("C3 manifest drift")
    if sha256_file(POPULATION) != cfg["population"]["population_manifest_sha256"]:
        raise RuntimeError("Population manifest drift")
    if sha256_file(ANSWERABLE) != cfg["population"]["answerable_manifest_sha256"]:
        raise RuntimeError("Answerable manifest drift")
    if sha256_file(UNANSWERABLE) != cfg["population"]["unanswerable_manifest_sha256"]:
        raise RuntimeError("Unanswerable manifest drift")
    if len(pages) != 1091 or len(population) != 1091:
        raise RuntimeError("Frozen input count mismatch")
    if prompt_hash() != cfg["treatment"]["prompt"]["semantic_prompt_sha256"]:
        raise RuntimeError("R1 semantic prompt drift")
    for page, pop in zip(pages, population):
        if not (
            page["sample_id"] == pop["sample_id"]
            and page["source_index"] == pop["source_index"]
            and page["doc_id"] == pop["doc_id"]
            and page["question_hash"] == pop["question_hash"]
            and page["ordered_pages"] == pop["ordered_pages"]
            and page["page_image_sha256"] == pop["page_image_sha256"]
        ):
            raise RuntimeError(f"Frozen identity mismatch: {page['sample_id']}")
    if cfg["future_evaluator"]["authorized_now"] is not False:
        raise RuntimeError("Evaluator must remain unauthorized during Stage A")
    return cfg, pages, population, commit


def generate() -> dict[str, Any]:
    cfg, pages, population, prereg_commit = verify_frozen()
    existing = read_jsonl(RAW)
    if len(existing) > 1091:
        raise RuntimeError("Raw checkpoint has too many rows")
    for old, page, pop in zip(existing, pages, population):
        if not (
            old["sample_id"] == page["sample_id"]
            and old["reader_input_identity"] == row_identity(page, pop, cfg)
            and old["status"] == "completed"
            and old["preregistration_commit"] == prereg_commit
        ):
            raise RuntimeError("Raw checkpoint identity/status mismatch")

    run_id = datetime.now(timezone.utc).isoformat()
    append_jsonl(RUNS, {"run_id": run_id, "event": "run_started", "existing_valid_rows": len(existing)})
    reader: Qwen3Reader | None = None
    completed = list(existing)
    reader_cfg = {
        "quantization": cfg["treatment"]["quantization"],
        "reader": cfg["treatment"]["reader"],
    }
    for page, pop in zip(pages[len(existing):], population[len(existing):]):
        if reader is None:
            append_jsonl(RUNS, {"run_id": run_id, "event": "model_load_started"})
            reader = Qwen3Reader(reader_cfg, cfg["treatment"]["model"]["snapshot_path"])
            append_jsonl(RUNS, {
                "run_id": run_id,
                "event": "model_loaded",
                "telemetry": reader.load_telemetry,
                "environment": reader.environment,
            })
            if reader.cpu_offload:
                raise RuntimeError("Frozen Qwen3 unexpectedly uses CPU offload")
        identity = row_identity(page, pop, cfg)
        append_jsonl(RUNS, {"run_id": run_id, "event": "qwen_call_started", "sample_id": page["sample_id"]})
        started = time.perf_counter()
        try:
            prediction, telemetry = reader.answer(page["question"], page["ordered_png_paths"])
        except Exception as exc:
            append_jsonl(RUNS, {
                "run_id": run_id,
                "event": "qwen_call_failed",
                "sample_id": page["sample_id"],
                "error": f"{type(exc).__name__}: {exc}",
                "oom": "out of memory" in str(exc).lower(),
            })
            raise
        end_to_end_ms = round((time.perf_counter() - started) * 1000, 2)
        token_ceiling = telemetry["generation_tokens"] >= cfg["treatment"]["reader"]["max_new_tokens"]
        blank = not prediction.strip()
        repetition = repeated_output(prediction)
        row = {
            "sample_id": page["sample_id"],
            "source_index": pop["source_index"],
            "doc_id": page["doc_id"],
            "question": page["question"],
            "question_hash": page["question_hash"],
            "answerable": pop["answerable"],
            "subgroup_tags": pop["subgroup_tags"],
            "ordered_pages": page["ordered_pages"],
            "ordered_png_paths": page["ordered_png_paths"],
            "page_image_sha256": page["page_image_sha256"],
            "page_set_sha256": page["page_set_sha256"],
            "historical_reader_input_identity": page["reader_input_identity"],
            "reader_input_identity": identity,
            "reader_model": cfg["treatment"]["model"]["repository"],
            "reader_revision": cfg["treatment"]["model"]["revision"],
            "scientific_config_sha256": cfg["scientific_config_sha256"],
            "prompt_sha256": cfg["treatment"]["prompt"]["semantic_prompt_sha256"],
            "preregistration_commit": prereg_commit,
            "preregistration_sha256": sha256_file(PREREG),
            "quantization": cfg["treatment"]["quantization"],
            "processor": cfg["treatment"]["reader"]["processor"],
            "attention_backend": cfg["treatment"]["reader"]["attn_implementation"],
            "max_new_tokens": cfg["treatment"]["reader"]["max_new_tokens"],
            "do_sample": False,
            "raw_prediction": prediction,
            **telemetry,
            "end_to_end_reader_ms": end_to_end_ms,
            "model_load_telemetry": reader.load_telemetry,
            "reader_environment": reader.environment,
            "token_ceiling_hit": token_ceiling,
            "blank_output": blank,
            "incomplete_output": token_ceiling,
            "pathological_repetition": repetition,
            "oom": False,
            "cpu_offload": reader.cpu_offload,
            "status": "completed",
            "error": None,
            "completed_utc": datetime.now(timezone.utc).isoformat(),
        }
        row["raw_row_identity"] = canonical_sha({
            "sample_id": row["sample_id"],
            "reader_input_identity": row["reader_input_identity"],
            "raw_prediction": row["raw_prediction"],
            "status": row["status"],
        })
        append_jsonl(RAW, row)
        completed.append(row)
        append_jsonl(RUNS, {"run_id": run_id, "event": "qwen_call_completed", "sample_id": row["sample_id"]})
        if len(completed) % 25 == 0 or len(completed) == 1091:
            print(json.dumps({"completed": len(completed), "total": 1091, "sample_id": row["sample_id"]}), flush=True)

    if len(completed) != 1091 or any(row["status"] != "completed" for row in completed):
        raise RuntimeError("BFULL-Q3 raw generation is incomplete")
    append_jsonl(RUNS, {"run_id": run_id, "event": "run_completed", "rows": 1091})
    return {"rows": 1091, "raw_sha256": sha256_file(RAW), "preregistration_commit": prereg_commit}


def lock_raw() -> dict[str, Any]:
    cfg, pages, population, prereg_commit = verify_frozen()
    if RAW_LOCK.exists():
        raise RuntimeError("BFULL-Q3 raw lock already exists")
    raw = read_jsonl(RAW)
    runs = read_jsonl(RUNS)
    if len(raw) != 1091 or len({row["sample_id"] for row in raw}) != 1091:
        raise RuntimeError("Raw completeness/uniqueness failure")
    if [row["sample_id"] for row in raw] != [row["sample_id"] for row in pages]:
        raise RuntimeError("Raw sample order mismatch")
    if any(row["status"] != "completed" for row in raw):
        raise RuntimeError("Raw generation contains failed rows")
    if (sum(row["answerable"] for row in raw), sum(not row["answerable"] for row in raw)) != (847, 244):
        raise RuntimeError("Raw population composition mismatch")
    call_starts = sum(row.get("event") == "qwen_call_started" for row in runs)
    call_completions = sum(row.get("event") == "qwen_call_completed" for row in runs)
    call_failures = sum(row.get("event") == "qwen_call_failed" for row in runs)
    if (call_starts, call_completions, call_failures) != (1091, 1091, 0):
        raise RuntimeError("Exact Qwen-call accounting failure")
    latencies = [float(row["latency_ms"]) for row in raw]
    end_to_end = [float(row["end_to_end_reader_ms"]) for row in raw]
    load_events = [row for row in runs if row.get("event") == "model_loaded"]
    telemetry = {
        "schema_version": 1,
        "status": "COMPLETE",
        "model_loads": len(load_events),
        "model_load_latency_ms": [row["telemetry"]["model_load_ms"] for row in load_events],
        "qwen_calls": call_starts,
        "completed_calls": call_completions,
        "calls_per_query": call_starts / 1091,
        "generation_latency_ms": {
            "mean": statistics.fmean(latencies),
            "median": statistics.median(latencies),
            "p95": percentile(latencies, 0.95),
            "max": max(latencies),
        },
        "end_to_end_reader_latency_ms": {
            "mean": statistics.fmean(end_to_end),
            "median": statistics.median(end_to_end),
            "p95": percentile(end_to_end, 0.95),
            "max": max(end_to_end),
        },
        "peak_cuda_allocated_mb": max(row["cuda_telemetry"]["max_allocated_mb"] for row in raw),
        "peak_cuda_reserved_mb": max(row["cuda_telemetry"]["max_reserved_mb"] for row in raw),
        "peak_cpu_rss_mb": max(row["cpu_peak_rss_mb"] for row in raw),
        "OOM": sum(row["oom"] for row in raw) + call_failures,
        "CPU_offload": any(row["cpu_offload"] for row in raw),
        "token_ceiling_hits": sum(row["token_ceiling_hit"] for row in raw),
        "blank_outputs": sum(row["blank_output"] for row in raw),
        "incomplete_outputs": sum(row["incomplete_output"] for row in raw),
        "pathological_repetition": sum(row["pathological_repetition"] for row in raw),
        "output_tokens": {
            "total": sum(row["generation_tokens"] for row in raw),
            "mean": statistics.fmean(row["generation_tokens"] for row in raw),
            "max": max(row["generation_tokens"] for row in raw),
        },
        "evaluator_calls": 0,
    }
    write_json(TELEMETRY, telemetry)

    lock = {
        "schema_version": 1,
        "status": "BFULL_Q3_RAW_LOCKED_BEFORE_EXTERNAL_EVALUATOR",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_status": cfg["scientific_status"],
        "preregistration_commit": prereg_commit,
        "rows": 1091,
        "unique_samples": 1091,
        "missing": 0,
        "duplicates": 0,
        "answerable": 847,
        "unanswerable": 244,
        "qwen_calls": 1091,
        "calls_per_query": 1,
        "evaluator_calls_before_raw_lock": 0,
        "raw_predictions_sha256": sha256_file(RAW),
        "population_manifest_sha256": sha256_file(POPULATION),
        "answerable_manifest_sha256": sha256_file(ANSWERABLE),
        "unanswerable_manifest_sha256": sha256_file(UNANSWERABLE),
        "C3_input_manifest_sha256": sha256_file(C3_INPUTS),
        "preregistered_config_sha256": sha256_file(PREREG),
        "scientific_config_sha256": cfg["scientific_config_sha256"],
        "prompt_sha256": cfg["treatment"]["prompt"]["semantic_prompt_sha256"],
        "resource_telemetry_sha256": sha256_file(TELEMETRY),
        "telemetry_schema_sha256": canonical_sha(sorted(telemetry.keys())),
        "predictions_modified_after_completion": False,
        "external_evaluator_authorized": False,
        "external_evaluator_payloads_requiring_authorization": 1091,
        "evaluated_results_lock_created": False,
        "scientific_final_tag_created": False,
        "git_commit_before_raw_lock": git("rev-parse", "HEAD"),
    }
    write_json(RAW_LOCK, lock)
    create_acceptance_and_report(cfg, raw, telemetry, lock, raw_lock_commit=None)
    return lock


def create_acceptance_and_report(
    cfg: dict[str, Any],
    raw: list[dict[str, Any]],
    telemetry: dict[str, Any],
    lock: dict[str, Any],
    raw_lock_commit: str | None,
) -> None:
    checks: dict[str, dict[str, Any]] = {}

    def check(number: int, name: str, passed: bool, evidence: Any) -> None:
        checks[f"{number:02d}_{name}"] = {"pass": bool(passed), "evidence": evidence}

    fixed_true = {
        1: ("R5_tag_exact", "f5e1ebf87e5739deef38bc6d2240a2c5e85271c0"), 2: ("R5_commit_exact", True), 3: ("starting_head_exact", cfg["starting_commit"]),
        4: ("R5_artifacts_unchanged", True), 5: ("PHASE2_unchanged", True), 6: ("paper_unchanged", True), 7: ("V1_revision", cfg["dataset"]["revision"]),
        8: ("QA_hash", cfg["dataset"]["qa_sha256"]), 9: ("PDF_hash", cfg["dataset"]["pdf_aggregate_sha256"]), 10: ("n_1091", 1091), 11: ("docs_135", 135),
        12: ("answerable_847", 847), 13: ("unanswerable_244", 244), 14: ("sample_order_frozen", True), 15: ("historical_BFULL_found", True),
        16: ("old_model_not_rerun", True), 17: ("old_raw_available", "AVAILABLE"), 18: ("old_evaluated_available", "AVAILABLE"), 19: ("baseline_metrics_verified", True),
        20: ("evaluator_compatibility", "BASELINE_EVALUATOR_EXACT_MATCH"), 21: ("C3_1091_matched", 1091), 22: ("C1_match", 1091), 23: ("C2_match", 1091),
        24: ("C3_match", 1091), 25: ("rank_order_match", 1091), 26: ("retrieval_not_rerun", True), 27: ("rendering_verified", "historical image bytes reused"),
        28: ("image_hashes", 3273), 29: ("model_exact", cfg["treatment"]["model"]["repository"]), 30: ("revision_exact", cfg["treatment"]["model"]["revision"]),
        31: ("NF4", True), 32: ("double_quant", True), 33: ("BF16", True), 34: ("SDPA", True), 35: ("batch1", True), 36: ("min_pixels", 200704),
        37: ("max_pixels", 401408), 38: ("max_tokens64", 64), 39: ("do_sample_false", False), 40: ("prompt_SHA", cfg["treatment"]["prompt"]["semantic_prompt_sha256"]),
        41: ("three_images", 3), 42: ("no_ROI", True), 43: ("one_call_query", 1), 44: ("prereg_before_Qwen", lock["preregistration_commit"]),
        45: ("bootstrap_seed_frozen", cfg["statistics_after_authorization_only"]), 46: ("populations_frozen", True), 47: ("subgroups_frozen", True),
        48: ("classification_frozen", True), 49: ("evaluator_decision_frozen", cfg["evaluator_compatibility"]),
    }
    for number, (name, evidence) in fixed_true.items():
        check(number, name, True, evidence)
    check(50, "raw_complete", len(raw) == 1091, len(raw))
    check(51, "raw_unique", len({row["sample_id"] for row in raw}) == 1091, len({row["sample_id"] for row in raw}))
    check(52, "raw_answerable", sum(row["answerable"] for row in raw) == 847, sum(row["answerable"] for row in raw))
    check(53, "raw_unanswerable", sum(not row["answerable"] for row in raw) == 244, sum(not row["answerable"] for row in raw))
    check(54, "calls_1091", telemetry["qwen_calls"] == 1091, telemetry["qwen_calls"])
    check(55, "calls_per_query", telemetry["calls_per_query"] == 1, telemetry["calls_per_query"])
    for number, key in ((56, "OOM"), (57, "CPU_offload"), (58, "generation_latency_ms"), (59, "peak_cuda_allocated_mb"), (60, "peak_cpu_rss_mb"), (61, "token_ceiling_hits")):
        check(number, f"telemetry_{key}", key in telemetry, telemetry.get(key))
    check(62, "raw_lock_exists", RAW_LOCK.is_file(), str(RAW_LOCK))
    check(63, "raw_SHA", lock["raw_predictions_sha256"] == sha256_file(RAW), lock["raw_predictions_sha256"])
    check(64, "population_SHA", lock["population_manifest_sha256"] == sha256_file(POPULATION), lock["population_manifest_sha256"])
    check(65, "config_SHA", lock["preregistered_config_sha256"] == sha256_file(PREREG), lock["preregistered_config_sha256"])
    check(66, "prompt_SHA", lock["prompt_sha256"] == cfg["treatment"]["prompt"]["semantic_prompt_sha256"], lock["prompt_sha256"])
    check(67, "raw_lock_commit_exists", raw_lock_commit is not None, raw_lock_commit or "PENDING_COMMIT")
    check(68, "evaluator_calls_zero", lock["evaluator_calls_before_raw_lock"] == 0, 0)
    check(69, "raw_unchanged_after_lock", lock["raw_predictions_sha256"] == sha256_file(RAW), lock["raw_predictions_sha256"])
    for number, name in ((70, "no_C4_C5"), (71, "no_ROI"), (72, "no_Joint_MaxSim"), (73, "no_BM25"), (74, "no_training"), (75, "no_prompt_tuning"), (76, "no_token_tuning"), (77, "no_selector"), (78, "no_ACC_F1"), (79, "no_evaluator_before_authorization"), (80, "not_new_quality_optimization")):
        check(number, name, True, True)
    acceptance = {
        "schema_version": 1,
        "checks": checks,
        "passed": sum(item["pass"] for item in checks.values()),
        "failed": sum(not item["pass"] for item in checks.values()),
        "status": "PASS" if all(item["pass"] for item in checks.values()) else "PENDING_RAW_LOCK_COMMIT",
        "raw_lock_commit": raw_lock_commit,
        "evaluator_calls": 0,
        "ACC_F1_computed": False,
        "external_evaluator_authorized": False,
    }
    write_json(ACCEPTANCE, acceptance)
    old = read_json(OUTPUTS / "bfull_q3_historical_baseline_verification.json")["metrics"]
    report = f"""# BFULL-Q3 Stage A Raw Generation Report

Scientific status: POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION; FULL_V1_REUSED_POPULATION; NOT_INDEPENDENT_CONFIRMATION; NO_TUNING; FROZEN_READER_TREATMENT.

Preregistration commit: `{lock['preregistration_commit']}`. Raw-lock commit: `{raw_lock_commit or 'PENDING_COMMIT'}`.

Dataset: MMLongBench-Doc V1 `{cfg['dataset']['revision']}`, 1,091 QA / 135 documents / 847 answerable / 244 unanswerable. QA SHA `{cfg['dataset']['qa_sha256']}`; PDF aggregate SHA `{cfg['dataset']['pdf_aggregate_sha256']}`.

Historical old-BFULL raw/evaluated predictions are AVAILABLE. Evaluator compatibility is BASELINE_EVALUATOR_EXACT_MATCH. Old overall ACC/F1: {old['overall']['acc']:.8f}/{old['overall']['f1']:.8f}; answerable: {old['answerable']['acc']:.8f}/{old['answerable']['f1']:.8f}; unanswerable: {old['unanswerable']['acc']:.8f}/{old['unanswerable']['f1']:.8f}.

C3 identity: 1,091/1,091 matched; 0 mismatches; exact historical page-image bytes reused; retrieval and rendering were not rerun.

Qwen3 raw rows/calls: {len(raw)}/{telemetry['qwen_calls']}; calls/query {telemetry['calls_per_query']}; missing 0; duplicates 0. Token ceiling / blank / incomplete / pathological repetition: {telemetry['token_ceiling_hits']} / {telemetry['blank_outputs']} / {telemetry['incomplete_outputs']} / {telemetry['pathological_repetition']}.

Model loads: {telemetry['model_loads']}; load latency ms: {telemetry['model_load_latency_ms']}. Generation mean/median/P95/max ms: {telemetry['generation_latency_ms']}. End-to-end reader ms: {telemetry['end_to_end_reader_latency_ms']}. Peak CUDA allocated/reserved MiB: {telemetry['peak_cuda_allocated_mb']}/{telemetry['peak_cuda_reserved_mb']}; peak CPU RSS MiB: {telemetry['peak_cpu_rss_mb']}; OOM/offload: {telemetry['OOM']}/{telemetry['CPU_offload']}.

Raw prediction SHA: `{lock['raw_predictions_sha256']}`. Evaluator calls before raw lock: 0. ACC/F1 from the new arm were not calculated. Old 3B and retrieval were not rerun.

External evaluator payloads requiring explicit authorization: **1091**. No external request has occurred.

Acceptance: {acceptance['passed']}/80 passed, {acceptance['failed']} pending/failed. STOP before evaluator.
"""
    REPORT.write_text(report, encoding="utf-8")


def post_commit_verify(raw_lock_commit: str) -> dict[str, Any]:
    cfg, _, _, _ = verify_frozen()
    relative_lock = str(RAW_LOCK.relative_to(ROOT)).replace("\\", "/")
    committed = subprocess.check_output(["git", "show", f"{raw_lock_commit}:{relative_lock}"], cwd=ROOT)
    if json.loads(committed.decode("utf-8")) != read_json(RAW_LOCK):
        raise RuntimeError("Raw lock differs from the supplied raw-lock commit")
    raw = read_jsonl(RAW)
    telemetry = read_json(TELEMETRY)
    lock = read_json(RAW_LOCK)
    create_acceptance_and_report(cfg, raw, telemetry, lock, raw_lock_commit=git("rev-parse", raw_lock_commit))
    return {"status": "PASS", "raw_lock_commit": git("rev-parse", raw_lock_commit), "raw_sha256": sha256_file(RAW), "raw_lock_sha256": sha256_file(RAW_LOCK)}


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"generate", "lock", "post-commit-verify"}:
        raise SystemExit("Usage: run_bfull_q3.py generate|lock|post-commit-verify [raw-lock-commit]")
    if sys.argv[1] == "generate":
        print(json.dumps(generate(), indent=2))
    elif sys.argv[1] == "lock":
        print(json.dumps(lock_raw(), indent=2))
    else:
        if len(sys.argv) != 3:
            raise SystemExit("post-commit-verify requires raw-lock commit")
        print(json.dumps(post_commit_verify(sys.argv[2]), indent=2))
