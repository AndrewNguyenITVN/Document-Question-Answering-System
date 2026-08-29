import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from r3b.config import ARM_A_RAW, ARM_A_RAW_LOCK, ARM_A_RAW_SHA, ARM_A_RAW_LOCK_SHA, CATEGORIES, POPULATION
from r3b.io_utils import read_json, read_jsonl, sha256_file
from r3b.analysis import aggregate, mcnemar

def test_frozen_arm_a_identity_and_alignment():
    raw=read_jsonl(ARM_A_RAW); pop=read_json(POPULATION)
    assert sha256_file(ARM_A_RAW)==ARM_A_RAW_SHA
    assert sha256_file(ARM_A_RAW_LOCK)==ARM_A_RAW_LOCK_SHA
    assert len(raw)==len({r["sample_id"] for r in raw})==150
    assert [r["sample_id"] for r in raw]==[r["sample_id"] for r in pop]
    assert all(r["status"]=="completed" for r in raw)

def test_metric_and_mcnemar_helpers():
    rows=[{"official_score":1.0,"gold_answer":"x","api_extracted_answer":"x","doc_id":"a"},{"official_score":0.0,"gold_answer":"x","api_extracted_answer":"y","doc_id":"b"}]
    assert aggregate(rows)["acc"]==0.5
    assert mcnemar(rows,list(reversed(rows)))=={"rescue":1,"regression":1,"discordant":2,"exact_two_sided_p":1.0}

def test_project_has_no_forbidden_runtime_imports():
    text="\n".join(p.read_text(encoding="utf-8") for p in (ROOT/"src"/"r3b").glob("*.py"))
    for forbidden in ("transformers", "torch", "colpali_engine", "fitz", "pypdfium2"):
        assert forbidden not in text
    assert CATEGORIES==("single_page","cross_page","text_layout","table","chart_figure")
