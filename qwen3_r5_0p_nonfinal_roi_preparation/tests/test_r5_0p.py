import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r50p.io_utils import sha256_file
from r50p.pipeline import PIPELINE_SOURCE, bounds, prepare_population_and_c3


def test_frozen_policy_matches_implementation():
    policy = json.loads((PROJECT / "R5_0P_FROZEN_ROI_POLICY.json").read_text(encoding="utf-8"))
    assert policy["implementation_source_sha256"] == sha256_file(PIPELINE_SOURCE)
    assert policy["identity_contract"]["candidates_per_query"] == 27
    assert policy["identity_contract"]["roi_count"] == 1


def test_exact_overlapping_half_page_geometry():
    assert bounds(100, 200) == [
        [0, 0, 50, 100], [25, 0, 75, 100], [50, 0, 100, 100],
        [0, 50, 50, 150], [25, 50, 75, 150], [50, 50, 100, 150],
        [0, 100, 50, 200], [25, 100, 75, 200], [50, 100, 100, 200],
    ]


def test_exact_frozen_population_and_c3_identity():
    result, rows = prepare_population_and_c3()
    assert result["status"] == "PASS"
    assert result["n"] == result["unique_sample_ids"] == 20
    assert result["final150_sample_overlap"] == 0
    assert result["final150_document_overlap"] == 0
    assert len({(row["doc_id"], page["page_idx"]) for row in rows for page in row["pages"]}) == 58
    assert all(row["ordered_c3_page_ids"] == [page["page_idx"] for page in row["pages"]] for row in rows)


def test_selection_outputs_when_present():
    output = PROJECT / "outputs" / "r5_0p_selected_roi.jsonl"
    if not output.is_file():
        return
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == len({row["sample_id"] for row in rows}) == 20
    assert all(row["selected_count"] == 1 for row in rows)
    assert all(row["selected_c3_rank"] in (1, 2, 3) for row in rows)
    assert all(row["selected_region_idx"] in range(9) for row in rows)
