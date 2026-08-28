from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
PREREGISTERED = ROOT / "PC4_PREREGISTERED_CONFIG.json"
F10 = WORKSPACE / "final_heldout_population_f10"
PROTOCOL = F10 / "FINAL_PROTOCOL_FREEZE.json"
POPULATION = F10 / "outputs" / "final_heldout_population.json"
CORRECTIONS = F10 / "audit" / "final_heldout_page_corrections.json"
F11 = WORKSPACE / "f11_final_retrieval_test"
F11O = F11 / "outputs"
RANKINGS = F11O / "f11_colpali_full_rankings.jsonl"
C3_PAGES = F11O / "f11_c3_pages.jsonl"
C5_PAGES = F11O / "f11_c5_pages.jsonl"
PAGE_ROOT = F11 / "cache" / "pages_144dpi"
F12 = WORKSPACE / "f12_final_reader64_test"
F12O = F12 / "outputs"
F13 = WORKSPACE / "f13_oracle_decomposition_test"
F13_LOCK = F13 / "outputs" / "F13_MAIN_ANALYSIS_LOCK.json"
B1 = WORKSPACE / "b1_m3docrag_test"
ANSWER_EVAL = B1 / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = B1 / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = B1 / ".env"
C4_PAGES = OUTPUTS / "pc4_c4_pages.jsonl"
C4_RAW = OUTPUTS / "pc4_c4_raw_predictions.jsonl"
C4_EXTRACTED = OUTPUTS / "pc4_c4_openai_extracted.jsonl"

def config() -> dict:
    return json.loads(PREREGISTERED.read_text(encoding="utf-8"))

