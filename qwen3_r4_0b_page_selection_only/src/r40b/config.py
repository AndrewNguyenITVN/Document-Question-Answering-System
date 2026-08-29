from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "qwen3_r4_0b_page_selection_only"
OUTPUTS = PROJECT / "outputs"
BRANCH = "r4-0b-page-selection-only-gate"
STARTING_HEAD = "93b0f8cf104a4b4a1dfc18558b8b354b4f816a78"

R1 = ROOT / "qwen3_reader_upgrade"
R2 = ROOT / "qwen3_r2_bottleneck_analysis"
R3A = ROOT / "qwen3_r3a_bottleneck_intervention"
R3B = ROOT / "qwen3_r3b_auto_roi_evaluation"
R3C = ROOT / "qwen3_r3c_minimal_quality_upgrade"
R4 = ROOT / "qwen3_r4_sleuth_lite"
R41A = ROOT / "qwen3_r4_1a_direct_c5"

FINAL150 = ROOT / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
FINAL_C3 = ROOT / "f12_final_reader64_test" / "outputs" / "f12_c3_page_inputs.jsonl"
FINAL_C5 = ROOT / "f12_final_reader64_test" / "outputs" / "f12_c5_page_inputs.jsonl"
VALIDATION_POP = ROOT / "validation_population_test" / "outputs" / "validation150_population.json"
VALIDATION_MANIFEST = ROOT / "validation_population_test" / "outputs" / "validation150_manifest.json"
VALIDATION_CORRECTIONS = ROOT / "validation_population_test" / "audit" / "validation150_page_corrections.json"
VALIDATION_RANKINGS = ROOT / "validation_retrieval_v11_test" / "outputs" / "b1_colpali_full_rankings.jsonl"
VALIDATION_IMAGES = ROOT / "validation_retrieval_v11_test" / "cache" / "b1_pages"
R4_COHORT = R4 / "outputs" / "r4_technical_population.json"

ROLLBACK = PROJECT / "R4_0B_ROLLBACK_POINT.json"
SCREEN_CONFIG = PROJECT / "R4_0B_SCREEN_CONFIG.json"
PROVENANCE = OUTPUTS / "r4_0b_provenance_verification.json"
IDENTITY = OUTPUTS / "r4_0b_c3_c5_identity_verification.json"
TECH_POP = OUTPUTS / "r4_0b_technical_population_verification.json"
STAGE_A_SCREEN = OUTPUTS / "r4_0b_screen_technical_outputs.jsonl"
STAGE_A_FINAL = OUTPUTS / "r4_0b_final_technical_outputs.jsonl"
STAGE_A_TELEMETRY = OUTPUTS / "r4_0b_technical_telemetry.json"
STAGE_A_GATE = OUTPUTS / "r4_0b_stage_a_gate.json"
VALIDATION_INPUTS = OUTPUTS / "r4_0b_validation_safe_inputs.jsonl"
VALIDATION_SCREEN = OUTPUTS / "r4_0b_validation_screen_outputs.jsonl"
VALIDATION_RAW_LOCK = OUTPUTS / "R4_0B_VALIDATION_SCREEN_RAW_LOCK.json"

QWEN_REPOSITORY = "Qwen/Qwen3-VL-8B-Instruct"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = Path(r"C:\Users\Admin\.cache\huggingface\hub\models--Qwen--Qwen3-VL-8B-Instruct\snapshots\0c351dd01ed87e9c1b53cbc748cba10e6187ff3b")
SCREEN_MAX_NEW_TOKENS = 16
FINAL_MAX_NEW_TOKENS = 64
R1_PROMPT_SHA = "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
FINAL_C5_SHA = "b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772"
R41A_LOCK_SHA = "26b9e2b0801c6e1a9c11b1ef993cab39c8db3d418faa1a505e5500e9824dc1ea"

SCREEN_PROMPT = """You are given five retrieved document pages labeled P1 through P5
and a question.

Select the one to three pages that are most useful for answering the
question.

Return exactly one line:

SELECT: <page ranks>

Valid examples:

SELECT: P1
SELECT: P1,P4
SELECT: P2,P3,P5

Rules:

- Select 1 to 3 distinct pages.
- Only use P1, P2, P3, P4, or P5.
- Do not answer the question.
- Do not explain.
- Do not provide evidence text.
- Do not provide clues.
- Do not provide reasoning.
- Return only the SELECT line.

Question:
{question}"""


def prompt_sha() -> str:
    return hashlib.sha256(SCREEN_PROMPT.encode("utf-8")).hexdigest()


def frozen_reader_config() -> dict:
    return {
        "model": {"repository": QWEN_REPOSITORY, "revision": QWEN_REVISION},
        "quantization": {
            "load_in_4bit": True,
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_use_double_quant": True,
            "bnb_4bit_compute_dtype": "bfloat16",
        },
        "reader": {
            "dtype": "bfloat16",
            "device_map": "auto",
            "attn_implementation": "sdpa",
            "batch_size": 1,
            "processor": {"min_pixels": 200704, "max_pixels": 401408},
            "screen_max_new_tokens": SCREEN_MAX_NEW_TOKENS,
            "final_max_new_tokens": FINAL_MAX_NEW_TOKENS,
            "do_sample": False,
        },
    }
