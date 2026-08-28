from __future__ import annotations
import json, sys
from datetime import datetime, timezone
from .config import C4_PAGES, C4_RAW, F12, F12O, OUTPUTS, config
from .frozen import git, verify_frozen
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file, write_json

sys.path.insert(0,str(F12/"src"))
from f12.reader import FrozenReader64  # noqa: E402

def _base(p,cfg):
    return {"sample_id":p["sample_id"],"doc_id":p["doc_id"],"system":"C4","question":p["question"],"question_hash":p["question_hash"],"ordered_pages":p["ordered_pages"],"ordered_png_paths":p["ordered_png_paths"],"page_image_sha256":p["page_image_sha256"],"page_set_sha256":p["page_set_sha256"],"reader_input_identity":p["reader_input_identity"],"reader_config_hash":cfg["reader_config_sha256"],"reader_prompt_hash":cfg["reader_prompt_sha256"],"reader_model":cfg["model"],"reader_revision":cfg["revision"],"quantization":cfg["quantization"],"processor":cfg["processor"],"visual_tokens_per_page":cfg["visual_tokens_per_page"],"max_new_tokens":cfg["max_new_tokens"],"do_sample":cfg["do_sample"],"raw_prediction":"","generation_tokens":0,"latency_ms":0.0,"cuda_telemetry":{"max_allocated_mb":0.0,"max_reserved_mb":0.0},"status":"pending","error":None,"oom":False,"prediction_reused":False,"prediction_reuse_source":None,"original_generation_system":"C4"}

def _reuse_audit(pages):
    sources={s:read_jsonl(F12O/f"f12_{s.lower()}_raw_predictions.jsonl") for s in ("C3","C5","S3")}
    maps={s:{x["sample_id"]:x for x in rows} for s,rows in sources.items()}; records=[]
    for p in pages:
        matches=[s for s in maps if maps[s][p["sample_id"]]["reader_input_identity"]==p["reader_input_identity"]]
        records.append({"sample_id":p["sample_id"],"matching_f12_systems":matches,"reuse_source":matches[0] if matches else None,"full_identity_verified":bool(matches)})
    audit={"identity_rule":"sample_id + question + ordered pages + PNG hashes + model revision + reader config + prompt + decoding","logical_predictions":150,"reused":sum(bool(x["reuse_source"]) for x in records),"unique_reader_calls":sum(not x["reuse_source"] for x in records),"records":records}
    write_json(OUTPUTS/"pc4_reuse_audit.json",audit); return audit,maps

def generate():
    verify_frozen(); cfg=config()["reader"]; pages=read_jsonl(C4_PAGES); existing=read_jsonl(C4_RAW)
    if len(pages)!=150: raise RuntimeError("Run prepare first")
    for old,p in zip(existing,pages):
        if old["sample_id"]!=p["sample_id"] or old["reader_input_identity"]!=p["reader_input_identity"]: raise RuntimeError("Checkpoint identity mismatch")
    audit,maps=_reuse_audit(pages); run=datetime.now(timezone.utc).isoformat(); append_jsonl(OUTPUTS/"pc4_generation_runs.jsonl",{"run_id":run,"event":"started","existing_rows":len(existing)})
    reader=None; done=list(existing)
    for p in pages[len(existing):]:
        row=_base(p,cfg); rec=audit["records"][len(done)]; source=maps[rec["reuse_source"]][p["sample_id"]] if rec["reuse_source"] else None
        if source:
            row.update({k:source[k] for k in ("raw_prediction","generation_tokens","latency_ms","cuda_telemetry","reader_environment")}); row.update({"status":"completed","prediction_reused":True,"prediction_reuse_source":rec["reuse_source"],"original_generation_system":source.get("original_generation_system",rec["reuse_source"])})
        else:
            if reader is None: reader=FrozenReader64(cfg)
            try:
                pred,tel=reader.answer(p["question"],p["ordered_png_paths"],cfg); row.update({**tel,"raw_prediction":pred,"status":"completed","reader_environment":reader.environment})
            except RuntimeError as exc: row.update({"status":"C4_RUNTIME_FAILURE","error":f"{type(exc).__name__}: {exc}","oom":"out of memory" in str(exc).lower(),"reader_environment":reader.environment})
        row["completed_utc"]=datetime.now(timezone.utc).isoformat(); row["raw_row_identity"]=canonical_sha({k:row[k] for k in ("sample_id","system","reader_input_identity","raw_prediction","status")}); append_jsonl(C4_RAW,row); done.append(row)
        if len(done)%50==0 or row["status"]!="completed": print(json.dumps({"system":"C4","completed":len(done),"reused":sum(x["prediction_reused"] for x in done),"status":row["status"]}),flush=True)
    append_jsonl(OUTPUTS/"pc4_generation_runs.jsonl",{"run_id":run,"event":"completed","final_rows":len(done)})
    return {"logical_predictions":len(done),"unique_reader_calls":sum(not x["prediction_reused"] for x in done),"reused_calls":sum(x["prediction_reused"] for x in done),"failures":sum(x["status"]!="completed" for x in done),"raw_sha256":sha256_file(C4_RAW)}

def lock_raw():
    frozen=verify_frozen()
    if (OUTPUTS/"pc4_c4_openai_extracted.jsonl").exists(): raise RuntimeError("Extraction exists before raw lock")
    pages,rows=read_jsonl(C4_PAGES),read_jsonl(C4_RAW)
    if len(rows)!=150 or [x["reader_input_identity"] for x in rows]!=[x["reader_input_identity"] for x in pages]: raise RuntimeError("Incomplete/misaligned raw")
    lock={"status":"PC4_RAW_PREDICTIONS_LOCKED_BEFORE_GPT","created_utc":datetime.now(timezone.utc).isoformat(),"c4_pages_sha256":sha256_file(C4_PAGES),"c4_raw_sha256":sha256_file(C4_RAW),"reader_prompt_sha256":config()["reader"]["reader_prompt_sha256"],"reader_config_sha256":config()["reader"]["reader_config_sha256"],"git_commit_before_raw_lock":git("rev-parse","HEAD"),"rows":150,"completed":sum(x["status"]=="completed" for x in rows),"runtime_failures":sum(x["status"]!="completed" for x in rows),"unique_reader_calls":sum(not x["prediction_reused"] for x in rows),"reused_calls":sum(x["prediction_reused"] for x in rows),"evaluator_loaded_during_generation":False,"frozen":frozen}
    write_json(OUTPUTS/"PC4_RAW_PREDICTIONS_LOCK.json",lock); return lock

