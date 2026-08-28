from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
PREREGISTERED = ROOT / "F13_PREREGISTERED_CONFIG.json"
F10_ROOT = WORKSPACE / "final_heldout_population_f10"
PROTOCOL = F10_ROOT / "FINAL_PROTOCOL_FREEZE.json"
POPULATION = F10_ROOT / "outputs" / "final_heldout_population.json"
CORRECTIONS = F10_ROOT / "audit" / "final_heldout_page_corrections.json"
F11_ROOT = WORKSPACE / "f11_final_retrieval_test"
F11_OUTPUTS = F11_ROOT / "outputs"
PAGE_ROOT = F11_ROOT / "cache" / "pages_144dpi"
F12_ROOT = WORKSPACE / "f12_final_reader64_test"
F12_OUTPUTS = F12_ROOT / "outputs"
F12_LOCK = F12_OUTPUTS / "F12_MAIN_FINAL_RESULTS_LOCK.json"
B1_ROOT = WORKSPACE / "b1_m3docrag_test"
ANSWER_EVAL_SOURCE = B1_ROOT / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = B1_ROOT / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = B1_ROOT / ".env"
SYSTEMS = ("C3", "C5", "S3")


def config() -> dict:
    return json.loads(PREREGISTERED.read_text(encoding="utf-8"))


def f11_pages(system: str) -> Path:
    return F11_OUTPUTS / f"f11_{system.lower()}_pages.jsonl"


def f12_raw(system: str) -> Path:
    return F12_OUTPUTS / f"f12_{system.lower()}_raw_predictions.jsonl"


def f12_extracted(system: str) -> Path:
    return F12_OUTPUTS / f"f12_{system.lower()}_openai_extracted.jsonl"


def f12_metrics(system: str) -> Path:
    return F12_OUTPUTS / f"f12_{system.lower()}_metrics.json"


ORACLE_INPUTS = OUTPUTS / "f13_oracle_page_inputs.jsonl"
ORACLE_RAW = OUTPUTS / "f13_oracle_raw_predictions.jsonl"
ORACLE_EXTRACTED = OUTPUTS / "f13_oracle_openai_extracted.jsonl"

