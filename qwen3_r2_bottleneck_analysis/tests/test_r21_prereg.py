from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from r2.config import OUTPUTS, R21_PREREGISTERED  # noqa: E402
from r2.io_utils import read_json, read_jsonl, sha256_file  # noqa: E402


def test_feasibility_passed_without_offload_or_oom() -> None:
    gate = read_json(OUTPUTS / "qwen3_oracle_feasibility.json")
    assert gate["status"] == "PASS_1_TO_6_PAGES"
    assert gate["cpu_offload"] is False
    assert gate["device_map"] == {"": "0"}
    assert set(gate["cases"]) == {"1", "2", "3", "4", "5", "6"}
    assert all(case["status"] == "PASS" and case["oom"] is False for case in gate["cases"].values())


def test_gold_manifest_exact_and_preregistered() -> None:
    cfg = read_json(R21_PREREGISTERED)
    rows = read_jsonl(OUTPUTS / "qwen3_oracle_input_manifest.jsonl")
    assert len(rows) == len({row["sample_id"] for row in rows}) == 150
    assert len({row["doc_id"] for row in rows}) == 30
    assert Counter(row["gold_page_count"] for row in rows) == {1: 88, 2: 38, 3: 12, 4: 4, 5: 4, 6: 4}
    assert sha256_file(OUTPUTS / "qwen3_oracle_input_manifest.jsonl") == cfg["gold_inputs"]["manifest_sha256"]
    assert sha256_file(OUTPUTS / "qwen3_oracle_feasibility.json") == cfg["stage_gates"]["feasibility_sha256"]
    for row in rows:
        assert row["gold_page_count"] == len(row["gold_page_idx"]) == len(row["png_paths"]) == len(row["png_sha256"])
        assert not any(row[key] for key in ("global_page_offset", "padding", "truncation", "filler_pages", "invented_duplicates", "reranking"))


def test_reader_and_evaluator_are_frozen() -> None:
    cfg = read_json(R21_PREREGISTERED)
    assert cfg["model"]["revision"] == "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
    assert cfg["quantization"] == {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
        "bnb_4bit_compute_dtype": "bfloat16",
    }
    assert cfg["reader"]["attn_implementation"] == "sdpa"
    assert cfg["reader"]["processor"] == {"min_pixels": 200704, "max_pixels": 401408}
    assert cfg["reader"]["max_new_tokens"] == 64 and cfg["reader"]["do_sample"] is False
    assert cfg["prompt"]["semantic_prompt_sha256"] == "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
    assert cfg["evaluator"]["requested_model"] == "gpt-4o-2024-08-06"
    assert cfg["evaluator"]["prompt_sha256"] == "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"


def test_raw_checkpoint_or_lock_if_present() -> None:
    raw_path = OUTPUTS / "qwen3_oracle_raw_predictions.jsonl"
    if not raw_path.is_file():
        return
    rows = read_jsonl(raw_path)
    manifest = read_jsonl(OUTPUTS / "qwen3_oracle_input_manifest.jsonl")
    assert len(rows) == len({row["sample_id"] for row in rows}) == 150
    assert [row["sample_id"] for row in rows] == [row["sample_id"] for row in manifest]
    assert all(row["status"] == "completed" and row["error"] is None and row["oom"] is False for row in rows)
    lock_path = OUTPUTS / "QWEN3_ORACLE_RAW_LOCK.json"
    if lock_path.is_file():
        lock = read_json(lock_path)
        assert lock["status"] == "QWEN3_ORACLE_RAW_LOCKED_BEFORE_GOLD_EVALUATION"
        assert lock["raw_sha256"] == sha256_file(raw_path)
        assert lock["evaluator_calls_before_lock"] == 0
