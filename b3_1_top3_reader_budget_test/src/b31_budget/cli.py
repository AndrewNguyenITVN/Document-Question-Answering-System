from __future__ import annotations

import argparse
import json
import platform
import subprocess
from pathlib import Path

from .analysis import compare
from .config import (
    ELIGIBLE_RETRIEVAL, FROZEN_ELIGIBLE_POPULATION, FROZEN_READER32_OPENAI,
    FROZEN_RETRIEVAL, MAX_PIXELS, OFFICIAL_EXTRACTION_PROMPT, OPENAI_MODEL,
    OUTPUTS_ROOT, PROJECT_ROOT, PROMPT_SHA256, READER32_OPENAI, READER64_OPENAI,
    READER64_RAW, READER_BITS, READER_MODEL, TOP_K, VISUAL_TOKENS_PER_PAGE,
)
from .io_utils import read_jsonl, sha256_file, write_json, write_jsonl


def prepare() -> None:
    population = read_jsonl(FROZEN_ELIGIBLE_POPULATION)
    if len(population) != 37:
        raise ValueError(f"Frozen eligible population changed: {len(population)}")
    ids = [row["sample_id"] for row in population]
    retrieval = {row["sample_id"]: row for row in read_jsonl(FROZEN_RETRIEVAL)}
    reader32 = {row["sample_id"]: row for row in read_jsonl(FROZEN_READER32_OPENAI)}
    if any(sample_id not in retrieval or sample_id not in reader32 for sample_id in ids):
        raise ValueError("Eligible population is missing from frozen B1 artifacts")
    rows_retrieval = [retrieval[sample_id] for sample_id in ids]
    rows32 = [reader32[sample_id] for sample_id in ids]
    if any(len(row["retrieval_results"]) < TOP_K for row in rows_retrieval):
        raise ValueError("A row has fewer than three frozen pages")
    if {row["api_extraction_prompt_sha256"] for row in rows32} != {PROMPT_SHA256}:
        raise ValueError("Historical reader32 extraction prompt mismatch")
    if {row["api_extraction_requested_model"] for row in rows32} != {OPENAI_MODEL}:
        raise ValueError("Historical reader32 evaluator snapshot mismatch")
    write_jsonl(ELIGIBLE_RETRIEVAL, rows_retrieval)
    write_jsonl(READER32_OPENAI, rows32)
    print(json.dumps({"samples": len(ids), "same_order": True, "top_k": TOP_K}, indent=2))


def metrics() -> None:
    result = compare(
        READER32_OPENAI, READER64_OPENAI, FROZEN_ELIGIBLE_POPULATION,
        OUTPUTS_ROOT / "reader32_vs_reader64.json",
        OUTPUTS_ROOT / "reader32_vs_reader64_transitions.json",
    )
    print(json.dumps({"decision": result["decision"], "metrics": result["metrics"], "deltas": result["deltas"]}, indent=2))


def manifest() -> None:
    artifacts = {
        "frozen_retrieval": FROZEN_RETRIEVAL,
        "frozen_population": FROZEN_ELIGIBLE_POPULATION,
        "reader32_openai": READER32_OPENAI,
        "reader64_raw": READER64_RAW,
        "reader64_openai": READER64_OPENAI,
        "comparison": OUTPUTS_ROOT / "reader32_vs_reader64.json",
        "transitions": OUTPUTS_ROOT / "reader32_vs_reader64_transitions.json",
        "official_extraction_prompt": OFFICIAL_EXTRACTION_PROMPT,
    }
    nvidia = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
        text=True, encoding="utf-8", capture_output=True,
    )
    value = {
        "milestone": "B3.1 B1 top-3 reader32 vs reader64",
        "population": 37,
        "frozen_retrieval": {"top_k": TOP_K, "source": str(FROZEN_RETRIEVAL), "sha256": sha256_file(FROZEN_RETRIEVAL)},
        "reader": {
            "model": READER_MODEL,
            "bits": READER_BITS,
            "quantization": "NF4 double-quant, bfloat16 compute",
            "visual_tokens_per_page": VISUAL_TOKENS_PER_PAGE,
            "max_pixels": MAX_PIXELS,
            "do_sample": False,
            "budgets": [32, 64],
            "prompt": "Frozen B1 direct top-3 prompt",
        },
        "evaluator": {"model": OPENAI_MODEL, "prompt_sha256": PROMPT_SHA256, "temperature": 0.0},
        "software": {"python": platform.python_version()},
        "gpu": nvidia.stdout.strip() if nvidia.returncode == 0 else nvidia.stderr.strip(),
        "artifact_hashes": {name: sha256_file(path) for name, path in artifacts.items()},
        "commands": {
            "reader64": ".\\.venv\\Scripts\\python.exe -m b1_m3docrag.cli generate --input ..\\b3_1_top3_reader_budget_test\\outputs\\top3_frozen_retrieval_37.jsonl --output ..\\b3_1_top3_reader_budget_test\\outputs\\reader64_predictions.jsonl --top-k 3 --max-new-tokens 64 --max-pixels 401408",
            "gpt4o": ".\\.venv\\Scripts\\python.exe -m b1_m3docrag.cli extract-openai-answers --input ..\\b3_1_top3_reader_budget_test\\outputs\\reader64_predictions.jsonl --output ..\\b3_1_top3_reader_budget_test\\outputs\\reader64_openai_extracted.jsonl --model gpt-4o-2024-08-06",
        },
    }
    write_json(OUTPUTS_ROOT / "b31_experiment_manifest.json", value)
    print(json.dumps(value, indent=2))


def verify() -> None:
    comparison = json.loads((OUTPUTS_ROOT / "reader32_vs_reader64.json").read_text(encoding="utf-8"))
    raw64, ext64 = read_jsonl(READER64_RAW), read_jsonl(READER64_OPENAI)
    checks = {
        "population_37": len(raw64) == len(ext64) == 37,
        "same_sample_ids": [row["sample_id"] for row in raw64] == [row["sample_id"] for row in ext64] == comparison["population"]["sample_ids"],
        "same_frozen_top3": comparison["fairness"]["same_frozen_colpali_top3"],
        "reader64_no_failures": comparison["reader64_resources"]["failures"] == 0,
        "gpt4o_complete": all(row.get("api_extracted_answer") and not row.get("api_extraction_error") for row in ext64),
        "pinned_model": {row["api_extraction_requested_model"] for row in ext64} == {OPENAI_MODEL},
        "same_prompt_sha": {row["api_extraction_prompt_sha256"] for row in ext64} == {PROMPT_SHA256},
        "metrics_all_categories": set(comparison["metrics"]["reader64"]) == {"overall", "single_page", "cross_page", "text_layout", "table", "chart_figure"},
    }
    result = {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks}
    write_json(OUTPUTS_ROOT / "b31_acceptance_verification.json", result)
    print(json.dumps(result, indent=2))
    if result["status"] != "PASS":
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="B3.1 top-3 reader token-budget ablation")
    parser.add_argument("command", choices=("prepare", "metrics", "manifest", "verify"))
    args = parser.parse_args()
    {"prepare": prepare, "metrics": metrics, "manifest": manifest, "verify": verify}[args.command]()


if __name__ == "__main__":
    main()

