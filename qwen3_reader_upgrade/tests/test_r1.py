from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from r1.analysis import aggregate
from r1.config import technical
from r1.prompt_protocol import prompt_hash


def test_semantic_prompt_is_frozen_reader64():
    assert prompt_hash() == "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"


def test_technical_config_is_exact_reader_study():
    cfg = technical()
    assert cfg["model"]["repository"] == "Qwen/Qwen3-VL-8B-Instruct"
    assert len(cfg["model"]["revision"]) == 40
    assert cfg["quantization"] == {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
        "bnb_4bit_compute_dtype": "bfloat16",
    }
    assert cfg["reader"]["attn_implementation"] == "sdpa"
    assert cfg["reader"]["max_new_tokens"] == 64
    assert cfg["reader"]["do_sample"] is False


def test_frozen_aggregate_behavior():
    rows = [
        {"official_score": 1.0, "gold_answer": "x", "api_extracted_answer": "x"},
        {"official_score": 0.0, "gold_answer": "y", "api_extracted_answer": "Not answerable"},
    ]
    result = aggregate(rows)
    assert result["acc"] == 0.5
    assert result["precision"] == 1.0
    assert result["recall"] == 0.5

