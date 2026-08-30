import json,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/"src"))
from r51.config import PREREG
from r51.evaluator import parse_extraction
from r51.generation import anomalies
from r51.io_utils import canonical_sha,read_jsonl,sha256_text
from r51.preflight import verify_all,verify_provenance

def cfg():return json.loads(PREREG.read_text(encoding="utf-8"))
def test_preregistered_hashes_and_treatment():
    c=cfg();assert canonical_sha(c["prompt"]["r1_protocol"])==c["prompt"]["sha256"];assert sha256_text(c["prompt"]["roi_label_template"])==c["prompt"]["roi_label_sha256"];assert c["treatment"]["image_order"]==["C1_FULL_PAGE","C2_FULL_PAGE","C3_FULL_PAGE","FROZEN_SELECTED_SINGLE_ROI"]
def test_inputs_and_provenance():
    assert verify_provenance()["status"]=="PASS";p,c,r,b,pairs=verify_all(cfg());assert all(x["status"]=="PASS" for x in (p,c,r,b));assert len(pairs)==150;assert r["source_rank_counts"]=={"C1":51,"C2":56,"C3":43}
def test_frozen_gates_and_statistics():
    c=cfg();assert c["practical_gate"]=={"delta_ACC_pp_gte":0.0,"delta_F1_pp_gte":3.0,"rescues_gt_regressions":True};assert c["statistics"]["paired_bootstrap"]=={"draws":10000,"seed":20260825};assert c["statistics"]["document_cluster_bootstrap"]["seed"]==20260826
def test_technical_anomalies():
    assert anomalies("",1)["blank_output"];assert anomalies("Answer 12.",3)["output_complete"];assert anomalies("a b c a b c a b c",9)["repetition_anomaly"]
def test_evaluator_parser():
    assert parse_extraction("Extracted answer: 12\nAnswer format: Integer")==('12','Integer');assert parse_extraction("Extracted answer: Not answerable.\nAnswer format: String")[0]=="Not answerable"
def test_missing_checkpoint_is_empty(tmp_path):
    assert read_jsonl(tmp_path/"not-created.jsonl")==[]
