import os
import sys
import time
from .config import *
from .io_utils import canonical_sha, git, now, read_json, read_jsonl, sha256_file, write_json, write_jsonl
from .provenance import verify

def _identity(row, cfg):
    return canonical_sha({"sample_id": row["sample_id"], "question": row["question"], "raw_prediction": row["raw_prediction"], "requested_model": cfg["requested_model"], "prompt_sha256": cfg["prompt_sha256"], "request_config": {k: cfg[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")}})

def _helpers():
    source = str(WORKSPACE / "qwen3_reader_upgrade" / "src")
    if source not in sys.path: sys.path.insert(0, source)
    from r1.evaluator import _score_answer, parse_extraction
    return _score_answer, parse_extraction

def _client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)

def _require_prereg_committed():
    rel = PREREG.relative_to(WORKSPACE).as_posix()
    commit = git("log", "-n", "1", "--format=%H", "--", rel)
    if not commit: raise RuntimeError("Preregistration must be committed before evaluator")
    if git("status", "--porcelain", "--", rel): raise RuntimeError("Preregistration has uncommitted changes")
    return commit

def evaluate():
    verify(); prereg_commit = _require_prereg_committed(); prereg = read_json(PREREG); cfg = prereg["evaluator"]
    if sha256_file(EXTRACTION_PROMPT) != PROMPT_SHA or sha256_file(ANSWER_EVAL) != SCORER_SHA: raise RuntimeError("Frozen evaluator drift")
    raw, pop = read_jsonl(ARM_A_RAW), read_json(POPULATION)
    if len(raw) != 150 or [r["sample_id"] for r in raw] != [r["sample_id"] for r in pop]: raise RuntimeError("Arm A/population mismatch")
    meta = {r["sample_id"]: r for r in pop}; existing = read_jsonl(EXTRACTED)
    if len({r["sample_id"] for r in existing}) != len(existing): raise RuntimeError("Duplicate evaluator checkpoint")
    for old, source in zip(existing, raw):
        if old["sample_id"] != source["sample_id"] or old["evaluation_input_identity"] != _identity(source, cfg) or old["status"] != "completed": raise RuntimeError("Evaluator checkpoint mismatch")
    score_answer, parse_extraction = _helpers(); prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    api = None; ordered = list(existing); new_calls = 0
    for source in raw[len(existing):]:
        if api is None: api = _client()
        fields = None; last_error = None; started = time.perf_counter()
        for attempt in range(1, cfg["maximum_attempts"] + 1):
            try:
                completion = api.chat.completions.create(model=cfg["requested_model"], messages=[{"role":"user","content":prompt},{"role":"assistant","content":f"\n\nQuestion:{source['question']}\nAnalysis:{source['raw_prediction']}\n"}], temperature=cfg["temperature"], max_tokens=cfg["max_tokens"], top_p=cfg["top_p"], frequency_penalty=cfg["frequency_penalty"], presence_penalty=cfg["presence_penalty"])
                new_calls += 1; extraction_raw = (completion.choices[0].message.content or "").strip(); answer, fmt = parse_extraction(extraction_raw)
                if not answer: raise RuntimeError("Empty extracted answer")
                fields = {"api_extracted_answer":answer,"api_extracted_format":fmt,"api_extraction_raw":extraction_raw,"api_extraction_requested_model":cfg["requested_model"],"api_extraction_model":completion.model or cfg["requested_model"],"api_extraction_request_id":completion.id,"api_extraction_usage":completion.usage.model_dump() if completion.usage else None,"api_extraction_attempts":attempt,"api_extraction_ms":round((time.perf_counter()-started)*1000,2),"api_extraction_prompt_sha256":PROMPT_SHA,"api_extraction_config":{k:cfg[k] for k in ("temperature","max_tokens","top_p","frequency_penalty","presence_penalty")},"api_extraction_error":None}
                break
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < cfg["maximum_attempts"]: time.sleep(min(2**attempt, 10))
        if fields is None: raise RuntimeError(f"GPT extraction failed closed at {source['sample_id']}: {last_error}")
        gold = meta[source["sample_id"]]; score = float(score_answer(gold["answer"], fields["api_extracted_answer"], gold["answer_format"]))
        row = {**source, **fields, "gold_answer":gold["answer"], "answer_format":gold["answer_format"], "category_tags":gold["category_tags"], "official_score":score, "official_acc_positive":score>0, "evaluation_input_identity":_identity(source,cfg), "arm_a_raw_sha256":ARM_A_RAW_SHA, "preregistration_commit":prereg_commit, "status":"completed", "completed_utc":now()}
        ordered.append(row); write_jsonl(EXTRACTED, ordered)
        if len(ordered) % 10 == 0: print({"evaluated":len(ordered),"total":150}, flush=True)
    if len(ordered) != 150 or sha256_file(ARM_A_RAW) != ARM_A_RAW_SHA: raise RuntimeError("Evaluation incomplete or raw mutated")
    score_sha = canonical_sha([{"sample_id":r["sample_id"],"official_score":r["official_score"]} for r in ordered])
    lock = {"schema_version":1,"created_utc":now(),"status":"LOCKED","logical_rows":150,"arm_a_raw_sha256":ARM_A_RAW_SHA,"arm_a_raw_lock_sha256":ARM_A_RAW_LOCK_SHA,"extracted_predictions_sha256":sha256_file(EXTRACTED),"official_scores_canonical_sha256":score_sha,"evaluator_config":cfg,"evaluator_config_canonical_sha256":canonical_sha(cfg),"preregistration_commit":prereg_commit,"manual_scores":0,"new_qwen_generation":0,"colpali_reruns":0,"roi_recomputations":0}
    write_json(EVALUATED_LOCK, lock)
    return {"rows":150,"new_api_calls":new_calls,"lock":lock}
