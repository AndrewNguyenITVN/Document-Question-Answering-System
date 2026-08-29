from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "qwen3_r4_1a_direct_c5"
OUTPUTS = PROJECT / "outputs"

STARTING_HEAD = "57e48b18f79233099b79625ee0a7f2007cd3d684"
R3C_FAILURE_COMMIT = "204b2f4dc11b45acc2dff3097eb799c89028cbfc"
BRANCH = "r4-1a-direct-qwen3-c5-evaluation"

R1 = ROOT / "qwen3_reader_upgrade"
R2 = ROOT / "qwen3_r2_bottleneck_analysis"
R3B = ROOT / "qwen3_r3b_auto_roi_evaluation"
R4 = ROOT / "qwen3_r4_sleuth_lite"
F10 = ROOT / "final_heldout_population_f10"
F11 = ROOT / "f11_final_retrieval_test"
F12 = ROOT / "f12_final_reader64_test"
B1 = ROOT / "b1_m3docrag_test"

POPULATION = F10 / "outputs" / "final_heldout_population.json"
C3_INPUTS = F12 / "outputs" / "f12_c3_page_inputs.jsonl"
C5_INPUTS = F12 / "outputs" / "f12_c5_page_inputs.jsonl"
C5_RANKINGS = F11 / "outputs" / "f11_c5_pages.jsonl"
R1_RAW = R1 / "outputs" / "qwen3_c3_raw_predictions.jsonl"
R1_EVALUATED = R1 / "outputs" / "qwen3_extracted_predictions.jsonl"
R1_METRICS = R1 / "outputs" / "qwen3_metrics.json"
R1_RESOURCES = R1 / "outputs" / "qwen3_resource_telemetry.json"
R1_PROMPT_SOURCE = R1 / "src" / "r1" / "prompt_protocol.py"
EXTRACTION_PROMPT = B1 / "eval" / "prompt_for_answer_extraction.md"
ANSWER_SCORER = B1 / "src" / "b1_m3docrag" / "answer_eval.py"
ENV_PATH = B1 / ".env"

ROLLBACK = PROJECT / "R4_1A_ROLLBACK_POINT.json"
PREREGISTERED = PROJECT / "R4_1A_PREREGISTERED_CONFIG.json"
PROVENANCE = OUTPUTS / "r4_1a_provenance_verification.json"
C5_VERIFICATION = OUTPUTS / "r4_1a_c5_input_verification.json"
RAW = OUTPUTS / "r4_1a_direct_c5_raw_predictions.jsonl"
RAW_LOCK = OUTPUTS / "R4_1A_DIRECT_C5_RAW_LOCK.json"
EVALUATED = OUTPUTS / "r4_1a_evaluated_predictions.jsonl"
EVALUATED_LOCK = OUTPUTS / "R4_1A_EVALUATED_LOCK.json"

QWEN_REPOSITORY = "Qwen/Qwen3-VL-8B-Instruct"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = Path(
    r"C:\Users\Admin\.cache\huggingface\hub\models--Qwen--Qwen3-VL-8B-Instruct\snapshots\0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
)
READER_PROMPT_SHA = "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
C5_INPUT_SHA = "b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772"
EVALUATOR_PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"

TAGS = {
    "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
    "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
    "R3B-A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
}

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")


def reader_config() -> dict:
    return {
        "model": {"repository": QWEN_REPOSITORY, "revision": QWEN_REVISION, "snapshot_path": str(QWEN_SNAPSHOT)},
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
            "max_new_tokens": 64,
            "do_sample": False,
            "temperature": None,
        },
    }


def preregistered() -> dict:
    if not PREREGISTERED.is_file():
        raise RuntimeError("R4.1A preregistration missing")
    return json.loads(PREREGISTERED.read_text(encoding="utf-8"))

