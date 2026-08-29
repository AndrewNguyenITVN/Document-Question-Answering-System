from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from r3a.config import ARM_B_AMENDMENT, ARM_B_AMENDMENT_1, PREREG
from r3a.io_utils import canonical_sha, read_json
from r3a.prompts import ARM_A_PROTOCOL, EVIDENCE_PROTOCOL, SYNTHESIS_PROTOCOL, protocol_hash
from r3a.prompts import evidence_messages
from r3a.roi import _bounds


def test_preregistered_hash_and_frozen_prompts():
    cfg = read_json(PREREG)
    expected = canonical_sha({k: v for k, v in cfg.items() if k not in {"created_utc", "scientific_config_sha256"}})
    assert cfg["scientific_config_sha256"] == expected
    assert cfg["arm_a"]["input"]["prompt_sha256"] == protocol_hash(ARM_A_PROTOCOL)
    assert cfg["arm_b"]["page_extraction"]["prompt_sha256"] == protocol_hash(EVIDENCE_PROTOCOL)
    assert cfg["arm_b"]["synthesis"]["prompt_sha256"] == protocol_hash(SYNTHESIS_PROTOCOL)


def test_fixed_nine_overlapping_half_page_tiles():
    bounds = _bounds(1000, 800)
    assert len(bounds) == 9
    assert len({tuple(row) for row in bounds}) == 9
    assert bounds[0] == [0, 0, 500, 400]
    assert bounds[4] == [250, 200, 750, 600]
    assert bounds[8] == [500, 400, 1000, 800]


def test_no_human_or_answer_dependent_method():
    cfg = read_json(PREREG)
    assert cfg["arm_a"]["region_scorer"]["ocr"] is False
    assert "human annotation" in cfg["prohibited"]
    assert "gold answer localization" in cfg["prohibited"]
    assert cfg["arm_b"]["agent_loop"] is False
    assert cfg["arm_b"]["repeated_retrieval"] is False


def test_evidence_json_schema_braces_are_literal():
    messages = evidence_messages("What is X?", 2, object())
    text = messages[0]["content"][-1]["text"]
    assert '{"relevant": true_or_false, "evidence": ["short factual item"]}' in text
    assert text.endswith("Question: What is X?")


def test_arm_b_amendment_changes_only_output_budget():
    cfg = read_json(PREREG)
    amendment = read_json(ARM_B_AMENDMENT_1)
    assert amendment["original_max_new_tokens"] == cfg["arm_b"]["page_extraction"]["max_new_tokens"] == 96
    assert amendment["amended_max_new_tokens"] == 192
    assert amendment["semantic_prompt_changed"] is False
    assert amendment["prompt_sha256"] == cfg["arm_b"]["page_extraction"]["prompt_sha256"]
    assert amendment["model_changed"] is False
    assert amendment["arm_a_changed"] is False
    assert amendment["parameter_sweep"] is False


def test_final_arm_b_amendment_is_prompt_preserving_and_terminal():
    cfg = read_json(PREREG)
    amendment = read_json(ARM_B_AMENDMENT)
    assert amendment["budget_history"] == [96, 192, 768]
    assert amendment["amended_max_new_tokens"] == 768
    assert amendment["semantic_prompt_changed"] is False
    assert amendment["prompt_sha256"] == cfg["arm_b"]["page_extraction"]["prompt_sha256"]
    assert amendment["evaluator_or_scores_inspected"] is False
    assert amendment["further_budget_escalation_allowed"] is False
