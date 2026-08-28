from __future__ import annotations
import json,sys
from datetime import datetime,timezone
from .config import F12,OUTPUTS,PAGE_INPUTS,RAW,cfg
from .frozen import git,verify
from .io_utils import append_jsonl,canonical_sha,read_json,read_jsonl,sha256_file,write_json
sys.path.insert(0,str(F12/"src"))
from f12.reader import FrozenReader64  # noqa:E402

def verify_retrieval_lock():
    p=OUTPUTS/"BFULL_RETRIEVAL_LOCK.json"
    if not p.is_file(): raise RuntimeError("Retrieval lock missing")
    rel=str(p.relative_to(OUTPUTS.parent.parent)).replace("\\","/")
    if not git("log","--format=%H","--",rel): raise RuntimeError("Retrieval lock not committed")
    lock=read_json(p)
    if sha256_file(PAGE_INPUTS)!=lock["c3_page_inputs_sha256"]: raise RuntimeError("C3 page inputs changed after retrieval lock")
    return lock
def base(p,c):
    return {"sample_id":p["sample_id"],"doc_id":p["doc_id"],"system":"C3","question":p["question"],"question_hash":p["question_hash"],"ordered_pages":p["ordered_pages"],"ordered_png_paths":p["ordered_png_paths"],"page_image_sha256":p["page_image_sha256"],"page_set_sha256":p["page_set_sha256"],"reader_input_identity":p["reader_input_identity"],"reader_config_hash":c["reader_config_sha256"],"reader_prompt_hash":c["reader_prompt_sha256"],"reader_model":c["model"],"reader_revision":c["revision"],"quantization":c["quantization"],"processor":c["processor"],"visual_tokens_per_page":c["visual_tokens_per_page"],"max_new_tokens":c["max_new_tokens"],"do_sample":c["do_sample"],"raw_prediction":"","generation_tokens":0,"latency_ms":0.0,"cuda_telemetry":{"max_allocated_mb":0.0,"max_reserved_mb":0.0},"status":"pending","error":None,"oom":False,"prediction_reused":False,"original_generation_system":"BFULL_C3"}
def generate():
    verify(); verify_retrieval_lock(); c=cfg()["reader"]; pages=read_jsonl(PAGE_INPUTS); old=read_jsonl(RAW)
    if len(pages)!=1091: raise RuntimeError("Page inputs incomplete")
    for i,(x,p) in enumerate(zip(old,pages)):
        if x["sample_id"]!=p["sample_id"] or x["reader_input_identity"]!=p["reader_input_identity"]: raise RuntimeError(f"Reader checkpoint mismatch {i}")
    run=datetime.now(timezone.utc).isoformat(); append_jsonl(OUTPUTS/"bfull_generation_runs.jsonl",{"run_id":run,"event":"started","existing_rows":len(old)})
    reader=None; done=list(old)
    for p in pages[len(old):]:
        row=base(p,c)
        if reader is None: reader=FrozenReader64(c)
        try:
            pred,tel=reader.answer(p["question"],p["ordered_png_paths"],c); row.update({**tel,"raw_prediction":pred,"status":"completed","reader_environment":reader.environment})
        except RuntimeError as exc: row.update({"status":"BFULL_RUNTIME_FAILURE","error":f"{type(exc).__name__}: {exc}","oom":"out of memory" in str(exc).lower(),"reader_environment":reader.environment})
        row["completed_utc"]=datetime.now(timezone.utc).isoformat(); row["raw_row_identity"]=canonical_sha({k:row[k] for k in ("sample_id","system","reader_input_identity","raw_prediction","status")}); append_jsonl(RAW,row); done.append(row)
        if len(done)%250==0 or len(done)==1091 or row["status"]!="completed": print(json.dumps({"reader_predictions":len(done),"status":row["status"]}),flush=True)
    append_jsonl(OUTPUTS/"bfull_generation_runs.jsonl",{"run_id":run,"event":"completed","final_rows":len(done)})
    if len(done)!=1091: raise RuntimeError("Reader outputs incomplete")
    return {"logical":1091,"completed":sum(x["status"]=="completed" for x in done),"failures":sum(x["status"]!="completed" for x in done),"oom":sum(x["oom"] for x in done),"raw_sha256":sha256_file(RAW)}
def lock_raw():
    verify(); retrieval=verify_retrieval_lock()
    if (OUTPUTS/"bfull_c3_openai_extracted.jsonl").exists(): raise RuntimeError("Evaluator output exists before raw lock")
    pages=read_jsonl(PAGE_INPUTS); rows=read_jsonl(RAW)
    if len(rows)!=1091 or [x["reader_input_identity"] for x in rows]!=[x["reader_input_identity"] for x in pages]: raise RuntimeError("Raw incomplete/misaligned")
    lock={"status":"BFULL_RAW_PREDICTIONS_LOCKED_BEFORE_GOLD_EVALUATION","created_utc":datetime.now(timezone.utc).isoformat(),"retrieval_lock_sha256":sha256_file(OUTPUTS/"BFULL_RETRIEVAL_LOCK.json"),"page_inputs_sha256":sha256_file(PAGE_INPUTS),"raw_predictions_sha256":sha256_file(RAW),"reader_prompt_sha256":cfg()["reader"]["reader_prompt_sha256"],"reader_config_sha256":cfg()["reader"]["reader_config_sha256"],"rows":1091,"completed":sum(x["status"]=="completed" for x in rows),"failures":sum(x["status"]!="completed" for x in rows),"oom":sum(x["oom"] for x in rows),"gold_answers_loaded":False,"evaluation_metadata_loaded":False,"git_commit_before_lock":git("rev-parse","HEAD")}; write_json(OUTPUTS/"BFULL_RAW_PREDICTIONS_LOCK.json",lock); return lock

