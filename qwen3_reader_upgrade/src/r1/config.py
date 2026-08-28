from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
TECHNICAL = ROOT / "R1_TECHNICAL_CONFIG.json"
PREREGISTERED = ROOT / "R1_PREREGISTERED_CONFIG.json"

F10 = WORKSPACE / "final_heldout_population_f10"
POPULATION = F10 / "outputs" / "final_heldout_population.json"
PROTOCOL = F10 / "FINAL_PROTOCOL_FREEZE.json"
CORRECTIONS = F10 / "audit" / "final_heldout_page_corrections.json"
F11 = WORKSPACE / "f11_final_retrieval_test"
C5_PAGES = F11 / "outputs" / "f11_c5_pages.jsonl"
F12 = WORKSPACE / "f12_final_reader64_test"
C3_PAGES = F12 / "outputs" / "f12_c3_page_inputs.jsonl"
OLD_C3_EXTRACTED = F12 / "outputs" / "f12_c3_openai_extracted.jsonl"
PC4 = WORKSPACE / "pc4_top4_paper_comparability_test"
C4_PAGES = PC4 / "outputs" / "pc4_c4_pages.jsonl"
OLD_C4_EXTRACTED = PC4 / "outputs" / "pc4_c4_openai_extracted.jsonl"
D1 = WORKSPACE / "deployment_freeze"
BFULL = WORKSPACE / "bfull_c3_full_v1"
B1 = WORKSPACE / "b1_m3docrag_test"
ANSWER_EVAL = B1 / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = B1 / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = B1 / ".env"

MODEL_VERIFICATION = OUTPUTS / "qwen3_model_verification.json"
ENVIRONMENT = OUTPUTS / "qwen3_environment.json"
FEASIBILITY = OUTPUTS / "qwen3_feasibility.json"
PAGE_VERIFICATION = OUTPUTS / "frozen_page_input_verification.json"
EXTRACTED = OUTPUTS / "qwen3_extracted_predictions.jsonl"

EXPECTED = {
    "tags": {
        "deployment-c3-freeze-v1": "8487be71d28ce69f43f5a3ce3541aa5dc67e9ade",
        "bfull-c3-full-v1": "2e59dcacc0d3bff65e344cd6630ca098502bfe66",
        "f11-final-retrieval-v1": "0200b3ea847a4130a5255a9980bfd1a09df8a6d5",
        "f12-final-reader64-v1": "9d88953c4ff1809803a86fe1182c43e2085780fe",
        "f13-oracle-decomposition-v1": "1543ba8a00c90e3791f55cc31f9627ec5a03ae1c",
        "pc4-top4-paper-comparability-v1": "20b61fdd76724774074c62c3217019be503d6982",
    },
    "files": {
        PROTOCOL: "00615e4409ab664ab95ea6204bf80c2c37d1fa4affcf91f13b7ce9107fee5b6e",
        POPULATION: "d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099",
        CORRECTIONS: "ad922db73d064171c96dab20694f4fac65a84ab41d3e8a12db09e2c16dd22dd6",
        C3_PAGES: "874b27979c5a24af2f703f8fa9cb693bd0ecb41f41d227721892968d007e9d54",
        C4_PAGES: "1351c29d922a6f2dfd88de897147e6b5c14a4349f547361330a6d7a0bb3c1528",
        OLD_C3_EXTRACTED: "01c4b111307aa4518d07819f1468cce8247ac47366858a2c9af5a1e36d4777bd",
        OLD_C4_EXTRACTED: "cf51d66d6d025610a238589acb522b1855e75b5c0ac5e9cefe2aced5db0a655a",
        F12 / "outputs" / "F12_MAIN_FINAL_RESULTS_LOCK.json": "367ef19467130fad66891f926fd1bcf98e768ea14137fc8939659a7f2fb35f48",
        PC4 / "outputs" / "PC4_MAIN_RESULTS_LOCK.json": "023ae42b71fb1152a3ac7af48cd3b843b227c289fd7942fcce802a82dc1e3ee4",
        D1 / "DEPLOYMENT_PROTOCOL_FREEZE.json": "aecc70793c8149d300825956da9fffddf5494b1472a4f69839eb9b766e9a3b86",
        BFULL / "outputs" / "BFULL_MAIN_RESULTS_LOCK.json": "53d8c6416a191f7d03d57b60668e6f1afd8807db3850456ffac8483d52d1f390",
        ANSWER_EVAL: "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e",
        EXTRACTION_PROMPT: "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3",
    },
}


def technical() -> dict:
    return json.loads(TECHNICAL.read_text(encoding="utf-8"))


def preregistered() -> dict:
    if not PREREGISTERED.is_file():
        raise RuntimeError("R1 preregistration does not exist")
    return json.loads(PREREGISTERED.read_text(encoding="utf-8"))


def raw_path(system: str) -> Path:
    return OUTPUTS / f"qwen3_{system.lower()}_raw_predictions.jsonl"


def raw_lock_path(system: str) -> Path:
    return OUTPUTS / f"QWEN3_{system.upper()}_RAW_LOCK.json"

