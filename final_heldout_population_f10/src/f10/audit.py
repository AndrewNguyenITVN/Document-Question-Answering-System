from __future__ import annotations
import html,json
from pathlib import Path
import fitz
from .config import AUDIT,PDFS,VIEWS
from .io_utils import read_json,write_json

ACCEPTED={"UNCHANGED","CORRECTED_PRINTED_TO_PDF_INDEX","CORRECTED_OFFSET","CORRECTED_MIXED_CONVENTION","CORRECTED_NON_OFFSET"}
EXCLUDED={"AMBIGUOUS","INVALID_DOCUMENT_MISMATCH","MISSING_EVIDENCE","OTHER_EXCLUDED"}
ALL_STATUSES=ACCEPTED|EXCLUDED|{"PENDING"}

def neighborhood(raw_pages:list[int],page_count:int)->list[int]:
    pages=set()
    for raw in raw_pages:
        for page in (raw-2,raw-1,raw,raw+1):
            if 0<=page<page_count: pages.add(page)
    return sorted(pages)

def create_audit_package(plan_path:Path,render:bool=True)->dict:
    plan=read_json(plan_path); records=[]; cards=[]; VIEWS.mkdir(parents=True,exist_ok=True)
    for candidate in plan["initial_primary"]+plan["reserve"]:
        pdf_path=PDFS/candidate["doc_id"]
        with fitz.open(pdf_path) as pdf:
            count=pdf.page_count; pages=neighborhood(candidate["raw_evidence_pages"],count); view_dir=VIEWS/candidate["sample_id"]
            if render:
                view_dir.mkdir(parents=True,exist_ok=True)
                for page_idx in pages:
                    target=view_dir/f"page_{page_idx:04d}.png"
                    if not target.exists(): pdf.load_page(page_idx).get_pixmap(matrix=fitz.Matrix(1.25,1.25),alpha=False).save(target)
        record={"sample_id":candidate["sample_id"],"doc_id":candidate["doc_id"],"question":candidate["question"],"answer":candidate["answer"],"candidate_role":candidate["candidate_role"],"candidate_order":candidate["candidate_order"],"raw_evidence_pages":candidate["raw_evidence_pages"],"audited_evidence_pages":[],"status":"PENDING","reason":"","audit_notes":"","included_final":False,"replacement_for":None,"pdf_page_count":count,"reviewed_page_indices":pages}
        records.append(record)
        images="".join(f'<figure><figcaption>zero-based page_idx {p}</figcaption><img src="views/{candidate["sample_id"]}/page_{p:04d}.png"></figure>' for p in pages)
        cards.append(f'<section id="{candidate["sample_id"]}"><h2>{candidate["sample_id"]} · {html.escape(candidate["doc_id"])}</h2><p><b>Role:</b> {candidate["candidate_role"]} #{candidate["candidate_order"]}</p><p><b>Question:</b> {html.escape(candidate["question"])}</p><p><b>Gold answer:</b> {html.escape(candidate["answer"])}</p><p><b>Raw evidence:</b> {candidate["raw_evidence_pages"]}</p><div>{images}</div></section>')
    registry={"schema_version":1,"dataset":"MMLongBench-Doc V1","audit_method":"Manual visual inspection of rendered PDF pages around each raw annotation; expand to other/full PDF pages whenever neighborhood evidence is insufficient. No OCR, retrieval, model, API, global offset, or text_available criterion.","global_page_transform_applied":False,"record_count":len(records),"records":records}
    write_json(AUDIT/"final_heldout_page_corrections.json",registry)
    (AUDIT/"final_heldout_audit_view.html").write_text('<!doctype html><meta charset="utf-8"><style>body{font-family:Arial;max-width:1500px;margin:auto}section{border-bottom:4px solid #333;padding:20px}figure{display:inline-block;vertical-align:top;width:31%}img{max-width:100%;border:1px solid #888}figcaption{font-weight:bold}</style>'+"".join(cards),encoding="utf-8")
    return registry

def validate_audit(registry:dict)->None:
    for r in registry["records"]:
        if r["status"] not in ALL_STATUSES: raise ValueError(f"Unknown audit status {r['status']}")
        if r["status"] in ACCEPTED:
            if not r["audited_evidence_pages"]: raise ValueError(f"Accepted without pages: {r['sample_id']}")
            if len(set(r["audited_evidence_pages"]))!=len(r["audited_evidence_pages"]): raise ValueError(f"Duplicate page: {r['sample_id']}")
            if not all(0<=int(p)<r["pdf_page_count"] for p in r["audited_evidence_pages"]): raise ValueError(f"Invalid page: {r['sample_id']}")
        if r["status"] in EXCLUDED and r["audited_evidence_pages"]: raise ValueError(f"Excluded record has gold pages: {r['sample_id']}")
