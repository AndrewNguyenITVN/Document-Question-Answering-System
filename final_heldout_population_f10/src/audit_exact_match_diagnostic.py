"""Audit aid only: literal gold-answer presence on already rendered annotation-neighborhood pages.

This never searches outside the preregistered audit neighborhood, assigns no
audit status, and is not used for sampling or retrieval.
"""
import json,re,sys
from pathlib import Path
import fitz
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
from f10.config import AUDIT,PDFS
from f10.io_utils import read_json,write_json

def norm(value): return re.sub(r"[^a-z0-9]+"," ",str(value).lower()).strip()
def main():
    registry=read_json(AUDIT/"final_heldout_page_corrections.json"); rows=[]
    for record in registry["records"]:
        answer=norm(record["answer"]); hits=[]
        with fitz.open(PDFS/record["doc_id"]) as pdf:
            for page_idx in record["reviewed_page_indices"]:
                text=norm(pdf.load_page(page_idx).get_text("text"));
                if answer and answer in text: hits.append(page_idx)
        raw=set(record["raw_evidence_pages"]); minus={x-1 for x in raw}; relation="NONE"
        if hits and set(hits)<=minus and not set(hits)&raw: relation="RAW_MINUS_ONE_ONLY"
        elif hits and set(hits)<=raw and not set(hits)&minus: relation="RAW_ONLY"
        elif hits and set(hits)&minus and set(hits)&raw: relation="BOTH"
        elif hits: relation="OTHER_NEIGHBOR"
        rows.append({"sample_id":record["sample_id"],"doc_id":record["doc_id"],"candidate_role":record["candidate_role"],"raw_evidence_pages":record["raw_evidence_pages"],"literal_answer_hit_pages":hits,"relation":relation})
    out={"purpose":"literal embedded-text presence audit aid only; no OCR, no whole-document search, no sampling/retrieval use, no automatic audit decisions","records":rows}
    write_json(AUDIT/"audit_exact_match_diagnostic.json",out)
    from collections import Counter
    print(json.dumps(Counter(r["relation"] for r in rows),indent=2))
if __name__=="__main__": main()
