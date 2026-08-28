from __future__ import annotations
import os,sys,time
from datetime import datetime,timezone
from .config import ENV_PATH,EXTRACTED,EXTRACTION_PROMPT,F12,OUTPUTS,RAW,cfg
from .frozen import git,verify
from .io_utils import canonical_sha,read_json,read_jsonl,sha256_file,write_jsonl
sys.path.insert(0,str(F12/"src"))
from f12.evaluator import parse_extraction  # noqa:E402
def ident(r,c): return canonical_sha({"question":r["question"],"raw_prediction":r["raw_prediction"],"requested_model":c["requested_model"],"prompt_sha256":c["prompt_sha256"],"request_config":{k:c[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")}})
def api_client():
    from dotenv import load_dotenv; from openai import OpenAI
    load_dotenv(ENV_PATH,override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0,timeout=60.0)
def raw_lock():
    p=OUTPUTS/"BFULL_RAW_PREDICTIONS_LOCK.json"
    if not p.is_file(): raise RuntimeError("Raw lock missing")
    rel=str(p.relative_to(OUTPUTS.parent.parent)).replace("\\","/")
    if not git("log","--format=%H","--",rel): raise RuntimeError("Raw lock not committed")
    x=read_json(p)
    if sha256_file(RAW)!=x["raw_predictions_sha256"]: raise RuntimeError("Raw predictions changed")
    return x
def extract():
    verify(); lock=raw_lock(); c=cfg()["evaluator"]; prompt=EXTRACTION_PROMPT.read_text(encoding="utf-8")
    if sha256_file(EXTRACTION_PROMPT)!=c["prompt_sha256"]: raise RuntimeError("Prompt drift")
    raw=read_jsonl(RAW); old=read_jsonl(EXTRACTED); sources={x["sample_id"]:x for x in raw}; by={}
    for x in old:
        if x["sample_id"] in by or x["evaluation_input_identity"]!=ident(sources[x["sample_id"]],c): raise RuntimeError("Evaluator checkpoint mismatch")
        by[x["sample_id"]]=x
    client=None
    for src in raw:
        if by.get(src["sample_id"],{}).get("status") in ("completed","runtime_failure"): continue
        identity=ident(src,c)
        if src["status"]!="completed": row={**src,"evaluation_input_identity":identity,"api_extracted_answer":"Fail to answer","api_extraction_requested_model":c["requested_model"],"api_extraction_model":None,"api_extraction_request_id":None,"api_extraction_attempts":0,"status":"runtime_failure"}
        else:
            if client is None: client=api_client()
            fields=None; err=None; started=time.perf_counter()
            for attempt in range(1,c["maximum_attempts"]+1):
                try:
                    out=client.chat.completions.create(model=c["requested_model"],messages=[{"role":"user","content":prompt},{"role":"assistant","content":f"\n\nQuestion:{src['question']}\nAnalysis:{src['raw_prediction']}\n"}],temperature=c["temperature"],max_tokens=c["max_tokens"],top_p=c["top_p"],frequency_penalty=c["frequency_penalty"],presence_penalty=c["presence_penalty"]); txt=(out.choices[0].message.content or "").strip(); answer,fmt=parse_extraction(txt)
                    if not answer: raise RuntimeError("Empty extracted answer")
                    fields={"api_extracted_answer":answer,"api_extracted_format":fmt,"api_extraction_raw":txt,"api_extraction_requested_model":c["requested_model"],"api_extraction_model":out.model or c["requested_model"],"api_extraction_request_id":out.id,"api_extraction_usage":out.usage.model_dump() if out.usage else None,"api_extraction_attempts":attempt,"api_extraction_ms":round((time.perf_counter()-started)*1000,2),"api_extraction_prompt_sha256":c["prompt_sha256"],"api_extraction_config":{k:c[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")},"api_extraction_error":None}; break
                except Exception as exc:
                    err=f"{type(exc).__name__}: {exc}"
                    if attempt<c["maximum_attempts"]: time.sleep(min(2**attempt,10))
            if fields is None: raise RuntimeError(f"GPT extraction fail-closed at {src['sample_id']}: {err}")
            row={**src,**fields,"evaluation_input_identity":identity,"evaluation_reused":False,"status":"completed"}
        row["completed_utc"]=datetime.now(timezone.utc).isoformat(); by[src["sample_id"]]=row; write_jsonl(EXTRACTED,[by[x["sample_id"]] for x in raw if x["sample_id"] in by])
        if len(by)%250==0 or len(by)==1091: print({"extracted":len(by),"api_calls":sum(x.get("api_extraction_request_id") is not None for x in by.values())},flush=True)
    ordered=[by[x["sample_id"]] for x in raw]
    if len(ordered)!=1091 or sha256_file(RAW)!=lock["raw_predictions_sha256"]: raise RuntimeError("Evaluation incomplete or raw changed")
    return {"rows":1091,"api_calls":sum(x.get("api_extraction_request_id") is not None for x in ordered),"sha256":sha256_file(EXTRACTED)}

