from __future__ import annotations
import ast,hashlib
from .config import OUTPUTS,PDFS,SAMPLES,cfg
from .io_utils import read_json,sha256_file,text_sha,write_json
def _list(v):
    if isinstance(v,list): return v
    x=ast.literal_eval(v)
    if not isinstance(x,list): raise ValueError(v)
    return x
def sample_id(i,r):
    stable=hashlib.sha1(f"{i}|{r['doc_id']}|{r['question']}".encode()).hexdigest()[:10]
    return f"mmlb-{i:04d}-{stable}"
def blind_samples():
    rows=read_json(SAMPLES)
    return [{"sample_id":sample_id(i,r),"source_index":i,"doc_id":str(r["doc_id"]),"question":str(r["question"]),"question_hash":text_sha(str(r["question"]))} for i,r in enumerate(rows)]
def gold_samples():
    rows=read_json(SAMPLES); out=[]
    for i,r in enumerate(rows):
        pages=[int(x) for x in _list(r["evidence_pages"])]
        sources=[str(x) for x in _list(r["evidence_sources"])]
        answer=str(r["answer"])
        out.append({"sample_id":sample_id(i,r),"source_index":i,"doc_id":str(r["doc_id"]),"question":str(r["question"]),"answer":answer,"answer_format":str(r["answer_format"]),"raw_evidence_pages":pages,"answerable":answer.strip().lower()!="not answerable","evidence_sources":sources,"doc_type":str(r["doc_type"])})
    return out
def verify_dataset():
    c=cfg()["dataset"]; pdfs=sorted(PDFS.glob("*.pdf")); hashes={p.name:sha256_file(p) for p in pdfs}; aggregate=hashlib.sha256("".join(f"{n}:{v}\n" for n,v in hashes.items()).encode()).hexdigest(); blind=blind_samples()
    actual={"revision":c["revision"],"qa_sha256":sha256_file(SAMPLES),"pdf_aggregate_sha256":aggregate,"qa_count":len(blind),"pdf_count":len(pdfs),"sample_order_sha256":hashlib.sha256("\n".join(x["sample_id"] for x in blind).encode()).hexdigest()}
    for k in ("qa_sha256","pdf_aggregate_sha256","qa_count","pdf_count"):
        if actual[k]!=c[k]: raise RuntimeError(f"Dataset mismatch {k}: {actual[k]}")
    result={**actual,"pdf_sha256":hashes,"exact_order_persisted":True,"gold_loaded":False,"all_checks_passed":True}; write_json(OUTPUTS/"bfull_dataset_verification.json",result); return result
