from __future__ import annotations

from datetime import datetime, timezone

from .config import ENVIRONMENT, FEASIBILITY, MODEL_VERIFICATION, PAGE_VERIFICATION, PREREGISTERED, TECHNICAL, technical
from .frozen import verify_frozen
from .io_utils import canonical_sha, read_json, sha256_file, write_json
from .prompt_protocol import PROTOCOL, prompt_hash


def create() -> dict:
    if PREREGISTERED.exists():
        raise RuntimeError("R1 preregistration already exists; scientific config is immutable")
    frozen = verify_frozen()
    model = read_json(MODEL_VERIFICATION)
    feasibility = read_json(FEASIBILITY)
    environment = read_json(ENVIRONMENT)
    if feasibility["status"] not in ("PASS_C3_C4", "PASS_C3_C4_HARDWARE_INFEASIBLE"):
        raise RuntimeError("C3 feasibility did not pass; preregistration forbidden")
    cfg = technical()
    if prompt_hash() != "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac":
        raise RuntimeError("Semantic Reader64 prompt drift")
    prereg = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "milestone": cfg["milestone"],
        "scientific_status": cfg["scientific_status"],
        "confirmatory": False,
        "population": frozen["population"],
        "frozen_inputs": {
            "technical_config_sha256": sha256_file(TECHNICAL),
            "page_verification_sha256": sha256_file(PAGE_VERIFICATION),
            "c3_pages_sha256": frozen["files"]["f12_final_reader64_test/outputs/f12_c3_page_inputs.jsonl"]["actual"],
            "c4_pages_sha256": frozen["files"]["pc4_top4_paper_comparability_test/outputs/pc4_c4_pages.jsonl"]["actual"],
            "no_colpali_rerun": True,
            "no_gold_used_for_inputs": True,
        },
        "model": model,
        "environment": environment,
        "quantization": cfg["quantization"],
        "reader": cfg["reader"],
        "prompt": {"semantic_protocol": PROTOCOL, "semantic_prompt_sha256": prompt_hash(), "model_specific_change": "Qwen3 processor chat-template plumbing only"},
        "feasibility": {"status": feasibility["status"], "artifact_sha256": sha256_file(FEASIBILITY), "c4_scientific_run_enabled": feasibility["cases"].get("C4", {}).get("status") == "PASS"},
        "evaluator": cfg["evaluator"],
        "metrics": ["ACC", "F1", "single_page", "cross_page", "text_layout", "table", "chart_figure"],
        "comparisons": ["Qwen3_C3_vs_frozen_Qwen2.5_C3", "Qwen3_C4_vs_Qwen3_C3"],
        "statistics": cfg["statistics"],
        "interpretation_rules": cfg["interpretation_rules"],
        "oom_policy": cfg["oom_policy"],
        "prohibited": ["retrieval rerun", "ColPali tuning", "top-k tuning", "C5", "S3", "BGE", "RRF", "P1", "P2", "region crop", "OCR", "agent", "BEAI", "deployment mutation", "historical mutation"],
    }
    prereg["scientific_config_sha256"] = canonical_sha({k: prereg[k] for k in ("model", "quantization", "reader", "prompt", "evaluator", "metrics", "comparisons", "statistics", "interpretation_rules", "oom_policy")})
    write_json(PREREGISTERED, prereg)
    return prereg
