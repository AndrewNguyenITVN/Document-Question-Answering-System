from __future__ import annotations

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r40b.config import FINAL_MAX_NEW_TOKENS, QWEN_REVISION, SCREEN_MAX_NEW_TOKENS, frozen_reader_config, prompt_sha


def test_frozen_reader_and_screen_contract():
    cfg = frozen_reader_config()
    assert QWEN_REVISION == "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
    assert cfg["quantization"]["bnb_4bit_quant_type"] == "nf4"
    assert cfg["quantization"]["bnb_4bit_use_double_quant"] is True
    assert cfg["reader"]["processor"] == {"min_pixels": 200704, "max_pixels": 401408}
    assert SCREEN_MAX_NEW_TOKENS == 16
    assert FINAL_MAX_NEW_TOKENS == 64
    assert prompt_sha() == "e58542e19e5650e2d335b0bba98a31453da99f76a564221216a713470ee1cdc4"
