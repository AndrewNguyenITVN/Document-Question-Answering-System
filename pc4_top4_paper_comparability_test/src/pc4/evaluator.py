from __future__ import annotations
import os, sys, time
from datetime import datetime, timezone
from .config import C4_EXTRACTED, C4_RAW, ENV_PATH, EXTRACTION_PROMPT, F12, OUTPUTS, config
from .frozen import git, verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl
sys.path.insert(0,str(F12/"src"))
from f12.evaluator import parse_extraction  # noqa: E402

def identity(r,c): return canonical_sha({"question":r["question"],"raw_prediction":r["raw_prediction"],"requested_model":c["requested_model"],"prompt_sha256":c["prompt_sha256"],"request_config":{k:c[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")}})
def client():
    from dotenv import load_dotenv; from openai import OpenAI
    load_dotenv(ENV_PATH,override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0,timeout=60.0)
def verify_lock():
    p=OUTPUTS/"PC4_RAW_PREDICTIONS_LOCK.json"
    if not p.is_file(): raise RuntimeError("Raw lock missing")
    rel=str(p.relative_to(OUTPUTS.parent.parent)).replace("\\","/")
    if not git("log","--format=%H","--",rel): raise RuntimeError("Raw lock not committed")
    lock=read_json(p)
    if sha256_file(C4_RAW)!=lock["c4_raw_sha256"]: raise RuntimeError("Raw changed after lock")
    return lock
def extract():
    verify_frozen(); lock=verify_lock(); cfg=config()["evaluator"]; prompt=EXTRACTION_PROMPT.read_text(encoding="utf-8")
    if sha256_file(EXTRACTION_PROMPT)!=cfg["prompt_sha256"]: raise RuntimeError("Evaluator prompt drift")
    raw=read_jsonl(C4_RAW); old=read_jsonl(C4_EXTRACTED); by={}
    source={x["sample_id"]:x for x in raw}
    for x in old:
        if x["sample_id"] in by or x["evaluation_input_identity"]!=identity(source[x["sample_id"]],cfg): raise RuntimeError("Extraction checkpoint mismatch")
        by[x["sample_id"]]=x
    api=None
    for src in raw:
        if by.get(src["sample_id"],{}).get("status") in ("completed","runtime_failure"): continue
        ident=identity(src,cfg)
        if src["status"]!="completed": row={**src,"evaluation_input_identity":ident,"api_extracted_answer":"Fail to answer","api_extraction_request_id":None,"api_extraction_model":None,"api_extraction_attempts":0,"status":"runtime_failure"}
        else:
            if api is None: api=client()
            fields=None; err=None; started=time.perf_counter()
            for attempt in range(1,cfg["maximum_attempts"]+1):
                try:
                    c=api.chat.completions.create(model=cfg["requested_model"],messages=[{"role":"user","content":prompt},{"role":"assistant","content":f"\n\nQuestion:{src['question']}\nAnalysis:{src['raw_prediction']}\n"}],temperature=cfg["temperature"],max_tokens=cfg["max_tokens"],top_p=cfg["top_p"],frequency_penalty=cfg["frequency_penalty"],presence_penalty=cfg["presence_penalty"])
                    raw_text=(c.choices[0].message.content or "").strip(); ans,fmt=parse_extraction(raw_text)
                    if not ans: raise RuntimeError("Empty extracted answer")
                    fields={"api_extracted_answer":ans,"api_extracted_format":fmt,"api_extraction_raw":raw_text,"api_extraction_requested_model":cfg["requested_model"],"api_extraction_model":c.model or cfg["requested_model"],"api_extraction_request_id":c.id,"api_extraction_usage":c.usage.model_dump() if c.usage else None,"api_extraction_attempts":attempt,"api_extraction_ms":round((time.perf_counter()-started)*1000,2),"api_extraction_prompt_sha256":cfg["prompt_sha256"],"api_extraction_config":{k:cfg[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")},"api_extraction_error":None}; break
                except Exception as exc:
                    err=f"{type(exc).__name__}: {exc}"
                    if attempt<cfg["maximum_attempts"]: time.sleep(min(2**attempt,10))
            if fields is None: raise RuntimeError(f"GPT extraction failed closed at {src['sample_id']}: {err}")
            row={**src,**fields,"evaluation_input_identity":ident,"evaluation_reused":False,"status":"completed"}
        row["completed_utc"]=datetime.now(timezone.utc).isoformat(); by[src["sample_id"]]=row; write_jsonl(C4_EXTRACTED,[by[x["sample_id"]] for x in raw if x["sample_id"] in by])
        if len(by)%50==0: print({"system":"C4","completed":len(by),"api_calls":sum(x.get("api_extraction_request_id") is not None for x in by.values())},flush=True)
    ordered=[by[x["sample_id"]] for x in raw]
    if len(ordered)!=150: raise RuntimeError("Extraction incomplete")
    if sha256_file(C4_RAW)!=lock["c4_raw_sha256"]: raise RuntimeError("Raw mutated")
    return {"rows":150,"api_calls":sum(x.get("api_extraction_request_id") is not None for x in ordered),"sha256":sha256_file(C4_EXTRACTED)}
