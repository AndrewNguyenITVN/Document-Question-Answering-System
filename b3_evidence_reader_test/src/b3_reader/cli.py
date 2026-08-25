from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import subprocess
from pathlib import Path

import torch

from .analysis import analyze, write_population_metrics
from .config import (
    B0_ROOT, B1_ROOT, B2_ROOT, CORRECTION_REGISTRY, DIRECT_CONTROL_MAX_NEW_TOKENS,
    EVIDENCE_EXTRACTION_MAX_NEW_TOKENS, FROZEN_ORACLE, FROZEN_ORACLE_METRICS,
    FROZEN_ORACLE_OPENAI, MAX_PIXELS, OFFICIAL_EXTRACTION_PROMPT, OPENAI_EVALUATOR_MODEL,
    OUTPUTS_ROOT, PROJECT_ROOT, READER_BITS, READER_MODEL, SYNTHESIS_MAX_NEW_TOKENS,
    VISUAL_TOKENS_PER_PAGE, WORKSPACE_ROOT,
)
from .evidence import prompt_metadata
from .io_utils import read_jsonl, sha256_file, write_json
from .openai_bridge import extract_answers
from .pipeline import resource_summary, run_direct_control, run_structured


DIRECT = OUTPUTS_ROOT / "b3_direct_control_predictions.jsonl"
STRUCTURED = OUTPUTS_ROOT / "b3_structured_predictions.jsonl"
DIRECT_OPENAI = OUTPUTS_ROOT / "b3_direct_control_openai_extracted.jsonl"
STRUCTURED_OPENAI = OUTPUTS_ROOT / "b3_structured_openai_extracted.jsonl"


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE_ROOT, text=True, encoding="utf-8").strip()


def cmd_direct(_: argparse.Namespace) -> None:
    run_direct_control(FROZEN_ORACLE, DIRECT)


def cmd_structured(_: argparse.Namespace) -> None:
    run_structured(FROZEN_ORACLE, STRUCTURED)


def cmd_extract(args: argparse.Namespace) -> None:
    source, output = (DIRECT, DIRECT_OPENAI) if args.population == "direct" else (STRUCTURED, STRUCTURED_OPENAI)
    extract_answers(source, output)


def cmd_metrics(_: argparse.Namespace) -> None:
    direct = write_population_metrics(DIRECT_OPENAI, OUTPUTS_ROOT / "b3_direct_control_openai_metrics.json")
    structured = write_population_metrics(STRUCTURED_OPENAI, OUTPUTS_ROOT / "b3_structured_openai_metrics.json")
    print(json.dumps({"direct": direct["metrics"], "structured": structured["metrics"]}, indent=2))


def cmd_analyze(_: argparse.Namespace) -> None:
    result = analyze(
        FROZEN_ORACLE_OPENAI, DIRECT_OPENAI, STRUCTURED_OPENAI,
        OUTPUTS_ROOT / "b3_direct_vs_structured.json",
        OUTPUTS_ROOT / "b3_structured_rescue_regression.json",
        OUTPUTS_ROOT / "b3_error_analysis.json",
        OUTPUTS_ROOT / "b3_table_diagnostic.json",
        OUTPUTS_ROOT / "b3_cross_page_diagnostic.json",
    )
    resources = resource_summary(DIRECT, STRUCTURED, OUTPUTS_ROOT / "b3_resource_telemetry.json")
    print(json.dumps({"metrics": result["comparison"]["metrics"], "decision": result["comparison"]["decision"], "rescue": {k: v for k, v in result["rescue"].items() if k != "details"}, "resources": resources}, indent=2))


def package_version(name: str) -> str:
    return importlib.metadata.version(name)


def cmd_manifest(_: argparse.Namespace) -> None:
    frozen, direct, structured = map(read_jsonl, (FROZEN_ORACLE, DIRECT, STRUCTURED))
    extracted = read_jsonl(STRUCTURED_OPENAI)
    prompts = prompt_metadata()
    nvidia = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
        text=True, encoding="utf-8", capture_output=True,
    )
    artifacts = {
        "frozen_oracle_predictions": FROZEN_ORACLE,
        "frozen_oracle_openai": FROZEN_ORACLE_OPENAI,
        "frozen_oracle_metrics": FROZEN_ORACLE_METRICS,
        "correction_registry": CORRECTION_REGISTRY,
        "official_extraction_prompt": OFFICIAL_EXTRACTION_PROMPT,
        "direct_predictions": DIRECT,
        "direct_openai": DIRECT_OPENAI,
        "direct_metrics": OUTPUTS_ROOT / "b3_direct_control_openai_metrics.json",
        "structured_predictions": STRUCTURED,
        "structured_openai": STRUCTURED_OPENAI,
        "structured_metrics": OUTPUTS_ROOT / "b3_structured_openai_metrics.json",
        "comparison": OUTPUTS_ROOT / "b3_direct_vs_structured.json",
        "rescue_regression": OUTPUTS_ROOT / "b3_structured_rescue_regression.json",
        "error_analysis": OUTPUTS_ROOT / "b3_error_analysis.json",
        "table_diagnostic": OUTPUTS_ROOT / "b3_table_diagnostic.json",
        "cross_page_diagnostic": OUTPUTS_ROOT / "b3_cross_page_diagnostic.json",
        "resource_telemetry": OUTPUTS_ROOT / "b3_resource_telemetry.json",
    }
    result = {
        "milestone": "B3.0 evidence-aware Oracle reader diagnostic",
        "branch": git("branch", "--show-current"), "implementation_commit": git("rev-parse", "HEAD"),
        "frozen_references": {
            "b0": {"commit": "c282026218f8247effc6e8ad5402834ceffb398b", "tag": "b0-bge-m3-smoke-v1"},
            "b1": {"commit": "787864290e615482336777d277769c7e06f5edad", "tag": "b1-m3docrag-smoke-v1"},
            "b2": {"commit": "8c02157", "tag": "b2-equal-rrf-negative-v1"},
        },
        "population": {"samples": len(frozen), "sample_ids": [r["sample_id"] for r in frozen],
                       "page_counts": [len(r["audited_gold_pages"]) for r in frozen],
                       "correction_registry_sha256": sha256_file(CORRECTION_REGISTRY)},
        "reader": {
            "model": READER_MODEL, "revision": "cached snapshot resolved by frozen Hugging Face cache",
            "bits": READER_BITS, "quantization": {"load_in_4bit": True, "type": "nf4", "double_quant": True, "compute_dtype": "bfloat16"},
            "visual_tokens_per_page": VISUAL_TOKENS_PER_PAGE, "max_pixels": MAX_PIXELS,
            "do_sample": False, "temperature": None, "direct_control_max_new_tokens": DIRECT_CONTROL_MAX_NEW_TOKENS,
            "evidence_extraction_max_new_tokens": EVIDENCE_EXTRACTION_MAX_NEW_TOKENS,
            "synthesis_max_new_tokens": SYNTHESIS_MAX_NEW_TOKENS,
            "parameter_devices": structured[0]["model_parameter_devices"],
        },
        "prompts": prompts,
        "fairness": {
            "same_sample_ids": [r["sample_id"] for r in direct] == [r["sample_id"] for r in structured],
            "same_gold_pages": [r["audited_gold_pages"] for r in direct] == [r["audited_gold_pages"] for r in structured],
            "same_reader_quantization_image_budget_decoding": True,
            "same_final_answer_budget": DIRECT_CONTROL_MAX_NEW_TOKENS == SYNTHESIS_MAX_NEW_TOKENS,
            "structured_only_independent_variable": "one-page evidence extraction plus text-only synthesis",
        },
        "evaluator": {
            "requested_model": OPENAI_EVALUATOR_MODEL,
            "actual_models": sorted({r["api_extraction_model"] for r in extracted}),
            "official_prompt_sha256": sha256_file(OFFICIAL_EXTRACTION_PROMPT),
            "extraction_prompt_sha256": sorted({r["api_extraction_prompt_sha256"] for r in extracted}),
            "config": extracted[0]["api_extraction_config"],
        },
        "software": {"python": platform.python_version(), "platform": platform.platform(),
                     "torch": torch.__version__, "transformers": package_version("transformers"),
                     "bitsandbytes": package_version("bitsandbytes"), "openai": package_version("openai")},
        "gpu_driver": nvidia.stdout.strip() if nvidia.returncode == 0 else nvidia.stderr.strip(),
        "artifact_hashes": {name: sha256_file(path) for name, path in artifacts.items()},
        "decision_rule": "Improve: F1 delta >= +0.02, rescues > regressions, text/layout F1 delta >= -0.05. Hurt: F1 delta <= -0.02 or regressions >= rescues+2. Otherwise no clear gain.",
    }
    write_json(OUTPUTS_ROOT / "b3_experiment_manifest.json", result)
    print(json.dumps(result, indent=2))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="B3.0 evidence-aware Oracle reader")
    sub = root.add_subparsers(dest="command", required=True)
    sub.add_parser("direct-control").set_defaults(func=cmd_direct)
    sub.add_parser("structured").set_defaults(func=cmd_structured)
    extract = sub.add_parser("extract-openai"); extract.add_argument("population", choices=("direct", "structured")); extract.set_defaults(func=cmd_extract)
    sub.add_parser("metrics").set_defaults(func=cmd_metrics)
    sub.add_parser("analyze").set_defaults(func=cmd_analyze)
    sub.add_parser("manifest").set_defaults(func=cmd_manifest)
    return root


def main() -> None:
    args = parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
