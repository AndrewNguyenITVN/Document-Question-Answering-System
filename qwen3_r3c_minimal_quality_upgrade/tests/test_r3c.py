import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from r3c.config import *
from r3c.io_utils import read_jsonl,sha256_file
from r3c.roi import bounds
from r3c.prompts import prompt_b_sha
def test_provenance_constants():
    assert sha256_file(R1_RAW)==R1_RAW_SHA and sha256_file(R3BA_LOCK)==R3BA_LOCK_SHA
    assert len(read_jsonl(R1_RAW))==150
def test_geometry():
    b=bounds(100,200); assert len(b)==9 and b[0]==[0,0,50,100] and b[-1]==[50,100,100,200]
def test_prompt_constraints():
    t=PROMPT_B.read_text(encoding="utf-8"); assert "at most three" in t and "Final answer:" in t and "JSON" not in t and len(prompt_b_sha())==64
