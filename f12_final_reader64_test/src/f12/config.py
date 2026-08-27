from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
PREREGISTERED = ROOT / "F12_PREREGISTERED_CONFIG.json"
PROTOCOL = WORKSPACE / "final_heldout_population_f10" / "FINAL_PROTOCOL_FREEZE.json"
POPULATION = WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
CORRECTIONS = WORKSPACE / "final_heldout_population_f10" / "audit" / "final_heldout_page_corrections.json"
F11_ROOT = WORKSPACE / "f11_final_retrieval_test"
F11_OUTPUTS = F11_ROOT / "outputs"
F11_MANIFEST = F11_OUTPUTS / "f11_experiment_manifest.json"
PAGE_ROOT = F11_ROOT / "cache" / "pages_144dpi"
B1_ROOT = WORKSPACE / "b1_m3docrag_test"
ANSWER_EVAL_SOURCE = B1_ROOT / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = B1_ROOT / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = B1_ROOT / ".env"
SYSTEMS = ("C3", "C5", "S3")


def config() -> dict:
    return json.loads(PREREGISTERED.read_text(encoding="utf-8"))


def f11_pages(system: str) -> Path:
    return F11_OUTPUTS / f"f11_{system.lower()}_pages.jsonl"


def page_inputs(system: str) -> Path:
    return OUTPUTS / f"f12_{system.lower()}_page_inputs.jsonl"


def raw_predictions(system: str) -> Path:
    return OUTPUTS / f"f12_{system.lower()}_raw_predictions.jsonl"


def extracted_predictions(system: str) -> Path:
    return OUTPUTS / f"f12_{system.lower()}_openai_extracted.jsonl"


def metrics_path(system: str) -> Path:
    return OUTPUTS / f"f12_{system.lower()}_metrics.json"

