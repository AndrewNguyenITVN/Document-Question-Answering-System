import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
from r50r.io_utils import canonical_sha, read_jsonl, sha256_text
from r50r.lifecycle import output_anomalies, verify_inputs, verify_provenance


def test_frozen_prompt_and_roi_label_hashes():
    config = json.loads((PROJECT / "R5_0R_TECHNICAL_CONFIG.json").read_text(encoding="utf-8"))
    assert canonical_sha(config["prompt"]["r1_protocol"]) == config["prompt"]["sha256"]
    assert sha256_text(config["prompt"]["roi_label_template"]) == config["prompt"]["roi_label_sha256"]


def test_config_is_exact_single_roi_one_call():
    config = json.loads((PROJECT / "R5_0R_TECHNICAL_CONFIG.json").read_text(encoding="utf-8"))
    assert config["prompt"]["image_order"] == ["C1_FULL_PAGE", "C2_FULL_PAGE", "C3_FULL_PAGE", "FROZEN_SELECTED_SINGLE_ROI"]
    assert config["scientific_feasibility"]["calls_per_query"] == 1
    assert config["reader"]["generation"] == {"max_new_tokens": 64, "do_sample": False}


def test_locked_provenance_and_inputs_pass():
    config = json.loads((PROJECT / "R5_0R_TECHNICAL_CONFIG.json").read_text(encoding="utf-8"))
    assert verify_provenance()["status"] == "PASS"
    integrity, population, pairs = verify_inputs(config)
    assert integrity["status"] == population["status"] == "PASS"
    assert len(pairs) == 20
    assert integrity["source_rank_distribution"] == {"C1": 8, "C2": 8, "C3": 4}


def test_anomaly_rules_are_deterministic():
    assert output_anomalies("", 1)["output_nonblank"] is False
    assert output_anomalies("The answer is 12.", 5)["output_complete"] is True
    assert output_anomalies("alpha beta gamma alpha beta gamma alpha beta gamma", 12)["repetition_anomaly"] is True
    assert output_anomalies("the answer is based on", 64)["output_complete"] is False


def test_generated_rows_when_present_are_technical_only_and_complete_schema():
    path = PROJECT / "outputs" / "r5_0r_technical_predictions.jsonl"
    if not path.exists():
        return
    rows = read_jsonl(path)
    assert len(rows) == 20
    assert all(row["input_image_count"] == 4 and row["qwen_calls"] == 1 for row in rows)
    forbidden = {"gold_answer", "official_score", "accuracy", "f1", "correct", "rescue", "regression"}
    assert all(not (forbidden & set(row)) for row in rows)
