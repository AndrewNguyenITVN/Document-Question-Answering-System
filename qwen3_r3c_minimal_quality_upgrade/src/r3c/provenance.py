from collections import Counter
from .config import *
from .io_utils import *

def verify():
    raw=read_jsonl(R1_RAW); ext=[r for r in read_jsonl(R1_EXTRACTED) if r["system"]=="C3"]; pop=read_json(POPULATION)
    checks={"r1_tag":git("rev-list","-n","1",R1_TAG)==R1_TARGET,"r2_tag":git("rev-list","-n","1",R2_TAG)==R2_TARGET,"r3ba_tag":git("rev-list","-n","1",R3BA_TAG)==START,"r3ba_lock":sha256_file(R3BA_LOCK)==R3BA_LOCK_SHA,"r3ba_decision":read_json(R3BA_LOCK)["decision"]=="AUTO_ROI_WEAK_SIGNAL","r1_raw":sha256_file(R1_RAW)==R1_RAW_SHA,"r1_extracted":sha256_file(R1_EXTRACTED)==R1_EXTRACTED_SHA,"population":sha256_file(POPULATION)==POP_SHA,"n150":len(raw)==len(ext)==len(pop)==150,"order": [r["sample_id"] for r in raw]==[r["sample_id"] for r in ext]==[r["sample_id"] for r in pop],"c3_three_pages":all(len(r["ordered_pages"])==len(r["ordered_png_paths"])==len(r["page_image_sha256"])==3 for r in raw),"page_hashes":all(sha256_file(p)==h for r in raw for p,h in zip(r["ordered_png_paths"],r["page_image_sha256"]))}
    if not all(checks.values()): raise RuntimeError([k for k,v in checks.items() if not v])
    out={"schema_version":1,"verified_utc":now(),"status":"PASS","checks":checks,"baseline":{"acc":sum(r["official_score"] for r in ext)/150,"f1":read_json(R1_METRICS)["new_qwen3_8b"]["C3"]["f1"]}}
    write_json(OUTPUTS/"r3c_provenance_verification.json",out); return out

def prepare_page_manifest():
    verify(); raw=read_jsonl(R1_RAW); usage=Counter((r["doc_id"],p) for r in raw for p in r["ordered_pages"]); source={}
    for r in raw:
        for rank,(idx,path,digest) in enumerate(zip(r["ordered_pages"],r["ordered_png_paths"],r["page_image_sha256"]),1): source[(r["doc_id"],idx)]={"source_image_path":path,"source_image_sha256":digest}
    rows=[]
    for doc,idx in sorted(usage):
        pdf=PDF_ROOT/doc
        rows.append({"doc_id":doc,"pdf_path":str(pdf.resolve()),"pdf_sha256":sha256_file(pdf),"page_idx":idx,"c3_usage_count":usage[(doc,idx)],**source[(doc,idx)]})
    write_jsonl(PAGE_MANIFEST,rows); return {"unique_pages":len(rows),"sha256":sha256_file(PAGE_MANIFEST)}

def prepare_rollback():
    verify(); write_json(ROLLBACK,{"schema_version":1,"created_utc":now(),"r1":{"tag":R1_TAG,"target":R1_TARGET,"safe_rollback":"ColPali C3 + Qwen3-VL-8B NF4"},"r2":{"tag":R2_TAG,"target":R2_TARGET},"r3b_a":{"tag":R3BA_TAG,"target":START,"main_lock_sha256":R3BA_LOCK_SHA},"current_starting_head":START})
