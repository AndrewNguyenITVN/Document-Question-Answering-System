from __future__ import annotations

import os
import re
import sys
import time

from .config import *
from .io_utils import append_jsonl, canonical_sha, git, read_json, read_jsonl, sha256_file, write_json
from .preflight import now


def parse_extraction(text: str):
    text=re.sub(r"</?answer>","",text,flags=re.I).strip()
    a=re.search(r"Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)",text,re.I|re.S)
    f=re.search(r"Answer format\s*:\s*([^\r\n]+)",text,re.I)
    answer=(a.group(1) if a else text).strip(); answer=re.split(r"\r?\n\s*Answer format\s*:",answer,maxsplit=1,flags=re.I)[0].strip()
    answer=re.sub(r"\r?\n\s*(Integer|Float|String|List)\s*$","",answer,flags=re.I).strip()
    if re.fullmatch(r"Not answerable[.!]?",answer,re.I): answer="Not answerable"
    elif re.fullmatch(r"Fail to answer[.!]?",answer,re.I): answer="Fail to answer"
    return answer,(f.group(1).strip() if f else "Unknown")


def _score(gold,prediction,fmt):
    source=str(WORKSPACE/"b1_m3docrag_test"/"src")
    if source not in sys.path: sys.path.insert(0,source)
    from b1_m3docrag.answer_eval import score_answer
    return float(score_answer(gold,prediction,fmt))


def _identity(row,cfg):
    return canonical_sha({"arm":row["arm"],"sample_id":row["sample_id"],"question":row["question"],"raw_prediction":row["raw_prediction"],"evaluator":cfg})


def evaluate():
    cfg=read_json(PREREG)["evaluator"]
    rel=RAW_LOCK.relative_to(WORKSPACE).as_posix()
    if not RAW_LOCK.is_file() or not git("log","-n","1","--format=%H","--",rel,cwd=WORKSPACE): raise RuntimeError("committed raw lock required before evaluator")
    lock=read_json(RAW_LOCK)
    if lock["status"]!="R5_1_SINGLE_ROI_RAW_LOCKED_BEFORE_EVALUATOR" or sha256_file(RAW)!=lock["raw_predictions_sha256"]: raise RuntimeError("raw lock drift")
    if sha256_file(EXTRACTION_PROMPT)!=cfg["prompt_sha256"] or sha256_file(ANSWER_EVAL)!=cfg["scorer_sha256"]: raise RuntimeError("frozen evaluator/scorer drift")
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ENV_PATH,override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    api=OpenAI(max_retries=0,timeout=60.0); prompt=EXTRACTION_PROMPT.read_text(encoding="utf-8")
    sources=read_jsonl(RAW); pop={r["sample_id"]:r for r in read_json(POPULATION)}
    records=read_jsonl(EVALUATOR_RECORDS); evaluated=read_jsonl(EVALUATED)
    if len(records)!=len(evaluated): raise RuntimeError("evaluator checkpoint length mismatch")
    for old,src in zip(evaluated,sources):
        if old["sample_id"]!=src["sample_id"] or old["evaluation_input_identity"]!=_identity(src,cfg): raise RuntimeError("evaluator checkpoint drift")
    for src in sources[len(evaluated):]:
        fields=None; last=None; started=time.perf_counter()
        for attempt in range(1,cfg["maximum_attempts"]+1):
            try:
                c=api.chat.completions.create(model=cfg["model"],messages=[{"role":"user","content":prompt},{"role":"assistant","content":f"\n\nQuestion:{src['question']}\nAnalysis:{src['raw_prediction']}\n"}],temperature=cfg["temperature"],max_tokens=cfg["max_tokens"],top_p=cfg["top_p"],frequency_penalty=cfg["frequency_penalty"],presence_penalty=cfg["presence_penalty"])
                raw=(c.choices[0].message.content or "").strip(); answer,fmt=parse_extraction(raw)
                if not answer: raise RuntimeError("empty extracted answer")
                fields={"api_extracted_answer":answer,"api_extracted_format":fmt,"api_extraction_raw":raw,"api_extraction_requested_model":cfg["model"],"api_extraction_model":c.model or cfg["model"],"api_extraction_request_id":c.id,"api_extraction_usage":c.usage.model_dump() if c.usage else None,"api_extraction_attempts":attempt,"api_extraction_ms":round((time.perf_counter()-started)*1000,2),"api_extraction_prompt_sha256":cfg["prompt_sha256"],"api_extraction_config":{k:cfg[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")},"api_extraction_error":None}; break
            except Exception as exc:
                last=f"{type(exc).__name__}: {exc}"
                if attempt<cfg["maximum_attempts"]: time.sleep(min(2**attempt,10))
        if fields is None: raise RuntimeError(f"evaluator failed closed at {src['sample_id']}: {last}")
        meta=pop[src["sample_id"]]; score=_score(meta["answer"],fields["api_extracted_answer"],meta["answer_format"]); identity=_identity(src,cfg)
        record={"sample_id":src["sample_id"],"doc_id":src["doc_id"],**fields,"evaluation_input_identity":identity,"created_utc":now()}
        row={**src,**fields,"gold_answer":meta["answer"],"answer_format":meta["answer_format"],"category_tags":meta["category_tags"],"official_score":score,"official_acc_positive":score>0,"evaluation_input_identity":identity,"status":"completed","evaluated_utc":now()}
        append_jsonl(EVALUATOR_RECORDS,record); append_jsonl(EVALUATED,row); records.append(record); evaluated.append(row)
        if len(evaluated)%10==0: print({"evaluated":len(evaluated),"total":150},flush=True)
    if len(evaluated)!=150 or sha256_file(RAW)!=lock["raw_predictions_sha256"]: raise RuntimeError("evaluation incomplete or raw drift")
    evaluated_lock={"schema_version":1,"created_utc":now(),"status":"R5_1_EVALUATED_LOCKED","rows":150,"raw_lock_sha256":sha256_file(RAW_LOCK),"raw_predictions_sha256":sha256_file(RAW),"evaluator_records_sha256":sha256_file(EVALUATOR_RECORDS),"evaluated_predictions_sha256":sha256_file(EVALUATED),"evaluator":cfg,"successful_rows":150,"total_request_attempts":sum(r["api_extraction_attempts"] for r in records),"manual_score_edits":0}
    write_json(EVALUATED_LOCK,evaluated_lock); return evaluated_lock
