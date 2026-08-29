from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r41a.config import ANSWER_SCORER, C5_INPUT_SHA, EVALUATOR_PROMPT_SHA, QWEN_REVISION, READER_PROMPT_SHA, SCORER_SHA, reader_config
from r41a.evaluator import _score_answer


def test_frozen_reader():
    cfg = reader_config()
    assert cfg["model"]["revision"] == QWEN_REVISION
    assert cfg["quantization"] == {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
        "bnb_4bit_compute_dtype": "bfloat16",
    }
    assert cfg["reader"]["processor"] == {"min_pixels": 200704, "max_pixels": 401408}
    assert cfg["reader"]["max_new_tokens"] == 64
    assert cfg["reader"]["do_sample"] is False


def test_frozen_identities():
    assert C5_INPUT_SHA == "b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772"
    assert READER_PROMPT_SHA == "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
    assert EVALUATOR_PROMPT_SHA == "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
    assert SCORER_SHA == "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"


def test_frozen_scorer_import_path():
    assert ANSWER_SCORER.is_file()
    assert _score_answer("42", "42", "Integer") == 1.0
