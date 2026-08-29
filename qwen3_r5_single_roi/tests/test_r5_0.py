import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r50.io_utils import sha256_text
from r50.preflight import audit_population, snapshot_embeddings, verify_final150_inputs


def test_roi_label_hash_is_frozen():
    label = "Supplementary high-resolution crop from retrieved page rank C{rank}:"
    assert sha256_text(label) == "860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9"


def test_config_is_one_call_single_roi():
    config = json.loads((PROJECT / "R5_0_TECHNICAL_CONFIG.json").read_text(encoding="utf-8"))
    assert config["prompt"]["image_order"] == ["C1_FULL_PAGE", "C2_FULL_PAGE", "C3_FULL_PAGE", "SELECTED_SINGLE_ROI"]
    assert config["scientific_feasibility_gate"]["qwen_calls_per_query"] == 1
    assert "second_ROI" in config["forbidden"]


def test_frozen_final150_inputs_are_intact_but_not_population():
    result = verify_final150_inputs()
    assert result["status"] == "PASS"
    assert result["sample_count"] == 150
    assert result["source_rank_counts"] == {"C1": 51, "C2": 56, "C3": 43}
    assert "never used as R5.0 technical population" in result["authoritative_scope"]


def test_population_fails_closed_without_reselection():
    result = audit_population()
    assert result["status"] == "R5_0_TECH_POPULATION_UNAVAILABLE"
    assert result["n"] == 0
    assert result["candidate_final150_sample_overlap"] == 0
    assert result["candidate_final150_document_overlap"] == 0
    assert result["already_selected_real_C3_single_ROI_count"] == 0
    assert result["ROI_recomputed"] is False
    assert result["ROI_reselected"] is False


def test_embedding_inventory_covers_every_physical_pt_file():
    result = snapshot_embeddings()
    assert result["file_count"] == 3537
    assert result["total_bytes"] == 938496969
    assert result["root_summary"] == [
        {
            "relative_root": "qwen3_r3a_bottleneck_intervention/cache/roi_embeddings",
            "file_count": 1889,
            "total_bytes": 501221593,
        },
        {
            "relative_root": "qwen3_r3c_minimal_quality_upgrade/cache/roi_embeddings",
            "file_count": 1648,
            "total_bytes": 437275376,
        },
    ]
