from __future__ import annotations

import math
import re
import statistics

from .config import *
from .io_utils import append_jsonl, canonical_sha, git, read_json, read_jsonl, sha256_text, write_json
from .preflight import now, run_preflight
from .reader import R50RReader


def anomalies(text: str, tokens: int) -> dict:
    stripped = text.strip(); words = re.findall(r"[\w%.$'-]+", stripped.lower())
    blank = not stripped
    unbalanced = any(stripped.count(a) != stripped.count(b) for a,b in (("(",")"),("[","]"),("{","}")))
    dangling = bool(re.search(r"(?:[,;:]|\b(?:and|or|with|from|to|the|a|an|of|for|in|on|at|by))\s*$", stripped, re.I))
    ceiling = tokens == 64
    incomplete = blank or unbalanced or dangling or (ceiling and len(words) >= 12 and not re.search(r"[.!?\]\)}\"']\s*$", stripped))
    repetition = any(words[i:i+w] == words[i+w:i+2*w] == words[i+2*w:i+3*w] for w in range(3, min(8,len(words)//3)+1) for i in range(len(words)-3*w+1))
    return {"token_ceiling_hit": ceiling, "blank_output": blank, "incomplete_output": incomplete, "repetition_anomaly": repetition, "output_complete": not incomplete}


def messages(row, roi, cfg):
    content=[]
    for rank,path in enumerate(row["ordered_png_paths"],1):
        content += [{"type":"text","text":f"Retrieved page rank {rank}:"},{"type":"image","image":path}]
    selected=roi["selected_roi"]
    content += [{"type":"text","text":cfg["prompt"]["roi_label_template"].format(rank=selected["c3_page_rank"])},{"type":"image","image":selected["crop_path"]}]
    content.append({"type":"text","text":cfg["prompt"]["semantic_instruction"].format(question=row["question"])})
    return [{"role":"user","content":content}]


def run_generation():
    cfg=read_json(PREREG)
    if canonical_sha(cfg["prompt"]["r1_protocol"]) != cfg["prompt"]["sha256"]: raise RuntimeError("R1 prompt hash mismatch")
    if sha256_text(cfg["prompt"]["roi_label_template"]) != cfg["prompt"]["roi_label_sha256"]: raise RuntimeError("ROI label hash mismatch")
    rel=PROJECT.relative_to(WORKSPACE)
    dirty=git("status","--porcelain","--",str(rel/"R5_1_PREREGISTERED_CONFIG.json"),str(rel/"src"),str(rel/"scripts"),cwd=WORKSPACE)
    if dirty: raise RuntimeError(f"preregistration/runner not committed cleanly: {dirty}")
    if RAW.exists() and RAW.stat().st_size: raise RuntimeError("existing/partial Arm-A raw file; no resume or rerun")
    pairs=run_preflight(); RAW.write_text("",encoding="utf-8")
    reader=R50RReader(cfg,cfg["reader"]["snapshot_path"])
    for position,(row,roi) in enumerate(pairs):
        text,t=reader.generate(messages(row,roi,cfg),64); a=anomalies(text,t["generation_tokens"]); selected=roi["selected_roi"]
        out={"position":position,"sample_id":row["sample_id"],"doc_id":row["doc_id"],"arm":"A_C3_PLUS_ONE_FROZEN_ROI","question":row["question"],"question_hash":row["question_hash"],"ordered_C3_page_ids":row["ordered_pages"],"ordered_C3_image_sha256":row["page_image_sha256"],"ROI_source_rank":selected["c3_page_rank"],"ROI_region_idx":selected["region_idx"],"ROI_crop_sha256":selected["crop_sha256"],"reader_model":cfg["reader"]["repository"],"reader_revision":cfg["reader"]["revision"],"prompt_sha256":cfg["prompt"]["sha256"],"ROI_label_sha256":cfg["prompt"]["roi_label_sha256"],"processor":cfg["reader"]["processor"],"generation_config":cfg["reader"]["generation"],"input_image_count":4,"raw_prediction":text,"generation_tokens":t["generation_tokens"],**a,"latency_ms":t["generation_latency_ms"],"cuda_telemetry":{"max_allocated_mb":t["peak_cuda_allocated_mib"],"max_reserved_mb":t["peak_cuda_reserved_mib"]},"cpu_peak_rss_mb":t["cpu_rss_mib"],"oom":False,"cpu_offload":reader.cpu_offload,"failure_status":None,"qwen_calls":1,"reader_environment":reader.environment,"model_load_telemetry":reader.load_telemetry,"status":"completed","completed_utc":now()}
        append_jsonl(RAW,out)
    rows=read_jsonl(RAW); lat=sorted(r["latency_ms"] for r in rows)
    resource={"schema_version":1,"created_utc":now(),"arm":"A_C3_PLUS_ONE_FROZEN_ROI","n":len(rows),"qwen_model_loads":reader.model_loads,"qwen_calls_total":reader.generation_calls,"qwen_calls_per_query":reader.generation_calls/len(rows),"mean_latency_ms":statistics.fmean(lat),"median_latency_ms":statistics.median(lat),"p95_latency_ms":lat[math.ceil(.95*len(lat))-1],"max_latency_ms":max(lat),"peak_cuda_allocated_mb":max(r["cuda_telemetry"]["max_allocated_mb"] for r in rows),"peak_cuda_reserved_mb":max(r["cuda_telemetry"]["max_reserved_mb"] for r in rows),"peak_cpu_rss_mb":max(r["cpu_peak_rss_mb"] for r in rows),"oom":sum(r["oom"] for r in rows),"cpu_offload":sum(r["cpu_offload"] for r in rows),"token_ceiling_hits":sum(r["token_ceiling_hit"] for r in rows),"ceiling_complete_hits":sum(r["token_ceiling_hit"] and r["output_complete"] for r in rows),"blank_outputs":sum(r["blank_output"] for r in rows),"incomplete_outputs":sum(r["incomplete_output"] for r in rows),"repetition_anomalies":sum(r["repetition_anomaly"] for r in rows),"failures":sum(r["status"]!="completed" for r in rows),"frozen_C3":read_json(R1_RESOURCES)["C3"],"no_intrinsic_speed_claim":True,"final150_C3_rerun_calls":0,"evaluator_calls":0}
    write_json(OUTPUTS/"r5_1_resource_telemetry.json",resource)
    return resource
