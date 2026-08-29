import os,sys,time
from .config import *
from .io_utils import *

def _helpers():
    sys.path.insert(0,str(R1/"src")); from r1.evaluator import _score_answer,parse_extraction; return _score_answer,parse_extraction
def _client():
    from dotenv import load_dotenv; from openai import OpenAI
    load_dotenv(ENV_PATH,override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0,timeout=60)
def _identity(r,cfg): return canonical_sha({"arm":r["arm"],"sample_id":r["sample_id"],"question":r["question"],"raw_prediction":r["raw_prediction"],"evaluator":cfg})
def evaluate():
    if not ARM_A_LOCK.is_file() or not ARM_B_LOCK.is_file(): raise RuntimeError("both raw locks required")
    for p in (ARM_A_LOCK,ARM_B_LOCK):
        if not git("log","-n","1","--format=%H","--",p.relative_to(WORKSPACE).as_posix()): raise RuntimeError("raw locks must be committed before evaluator")
    la,lb=read_json(ARM_A_LOCK),read_json(ARM_B_LOCK)
    if sha256_file(ARM_A_RAW)!=la["raw_sha256"] or sha256_file(ARM_B_RAW)!=lb["raw_sha256"]: raise RuntimeError("raw lock drift")
    cfg=read_json(PREREG)["evaluator"]
    if sha256_file(EXTRACTION_PROMPT)!=EVAL_PROMPT_SHA or sha256_file(ANSWER_EVAL)!=SCORER_SHA: raise RuntimeError("evaluator drift")
    sources=read_jsonl(ARM_A_RAW)+read_jsonl(ARM_B_RAW); pop={r["sample_id"]:r for r in read_json(POPULATION)}; existing=read_jsonl(EXTRACTED)
    for old,src in zip(existing,sources):
        if old["arm"]!=src["arm"] or old["sample_id"]!=src["sample_id"] or old["evaluation_input_identity"]!=_identity(src,cfg): raise RuntimeError("checkpoint drift")
    score,parse=_helpers(); prompt=EXTRACTION_PROMPT.read_text(encoding="utf-8"); api=None; rows=list(existing)
    for src in sources[len(existing):]:
        if api is None: api=_client()
        fields=None; err=None; started=time.perf_counter()
        for attempt in range(1,6):
            try:
                c=api.chat.completions.create(model=cfg["model"],messages=[{"role":"user","content":prompt},{"role":"assistant","content":f"\n\nQuestion:{src['question']}\nAnalysis:{src['raw_prediction']}\n"}],temperature=0,max_tokens=256,top_p=1,frequency_penalty=0,presence_penalty=0)
                raw=(c.choices[0].message.content or "").strip(); answer,fmt=parse(raw)
                if not answer: raise RuntimeError("empty")
                fields={"api_extracted_answer":answer,"api_extracted_format":fmt,"api_extraction_raw":raw,"api_extraction_requested_model":cfg["model"],"api_extraction_model":c.model,"api_extraction_request_id":c.id,"api_extraction_usage":c.usage.model_dump() if c.usage else None,"api_extraction_attempts":attempt,"api_extraction_ms":round((time.perf_counter()-started)*1000,2),"api_extraction_prompt_sha256":EVAL_PROMPT_SHA,"api_extraction_error":None}; break
            except Exception as e:
                err=f"{type(e).__name__}: {e}"; time.sleep(min(2**attempt,10)) if attempt<5 else None
        if fields is None: raise RuntimeError(f"fail closed {src['arm']}/{src['sample_id']}: {err}")
        gold=pop[src["sample_id"]]; official=float(score(gold["answer"],fields["api_extracted_answer"],gold["answer_format"]))
        row={**src,**fields,"gold_answer":gold["answer"],"answer_format":gold["answer_format"],"category_tags":gold["category_tags"],"official_score":official,"official_acc_positive":official>0,"evaluation_input_identity":_identity(src,cfg),"status":"completed","evaluated_utc":now()}; rows.append(row); write_jsonl(EXTRACTED,rows)
        if len(rows)%10==0: print({"evaluated":len(rows),"total":300},flush=True)
    lock={"schema_version":1,"created_utc":now(),"status":"LOCKED","rows":300,"arm_a_raw_sha256":la["raw_sha256"],"arm_b_raw_sha256":lb["raw_sha256"],"evaluated_sha256":sha256_file(EXTRACTED),"scores_sha256":canonical_sha([{"arm":r["arm"],"sample_id":r["sample_id"],"score":r["official_score"]} for r in rows]),"evaluator":cfg,"manual_edits":0}
    write_json(EVAL_LOCK,lock); return lock
