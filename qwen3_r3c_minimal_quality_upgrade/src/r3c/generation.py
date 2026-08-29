import sys
from pathlib import Path
from PIL import Image
from .config import *
from .io_utils import *
from .prompts import arm_a_messages,arm_b_messages,prompt_b_sha

def _commit():
    rel=PREREG.relative_to(WORKSPACE).as_posix(); c=git("log","-n","1","--format=%H","--",rel)
    if not c or git("status","--porcelain","--",rel): raise RuntimeError("preregistration must be committed and clean")
    return c
def _reader(cfg):
    sys.path.insert(0,str(R3A/"src")); from r3a.reader import R3AReader
    return R3AReader(cfg,read_json(R1_MODEL)["snapshot_path"])
def _images(paths): return [Image.open(Path(p)).convert("RGB") for p in paths]

def generate(arm):
    arm=arm.upper(); out=ARM_A_RAW if arm=="A" else ARM_B_RAW; lock=ARM_A_LOCK if arm=="A" else ARM_B_LOCK
    if arm not in ("A","B") or lock.exists(): raise RuntimeError("invalid or locked arm")
    commit=_commit(); cfg=read_json(PREREG); sources=read_jsonl(R1_RAW); selections=read_jsonl(SELECTED); smap={r["sample_id"]:r for r in selections}; existing=read_jsonl(out)
    if arm=="B" and not ARM_A_LOCK.is_file(): raise RuntimeError("Arm A must be raw-locked before Arm B")
    for old,src in zip(existing,sources):
        if old["sample_id"]!=src["sample_id"] or old["status"]!="completed": raise RuntimeError("checkpoint mismatch")
    reader=None
    for src in sources[len(existing):]:
        full=_images(src["ordered_png_paths"]); roi=None; sel=smap[src["sample_id"]]
        try:
            if reader is None: reader=_reader(cfg)
            if arm=="A":
                roi=Image.open(sel["selected_roi"]["crop_path"]).convert("RGB"); messages=arm_a_messages(src["question"],full,roi,sel["selected_roi"]); prompt_id=canonical_sha(cfg["arm_a"]["prompt"]); roi_meta=sel["selected_roi"]
            else: messages=arm_b_messages(src["question"],full); prompt_id=prompt_b_sha(); roi_meta=None
            text,t=reader.generate(messages,64)
            ident=canonical_sha({"arm":arm,"sample_id":src["sample_id"],"page_sha":src["page_image_sha256"],"roi_sha":roi_meta["crop_sha256"] if roi_meta else None,"prompt":prompt_id,"config":cfg["scientific_config_sha256"]})
            row={"arm":arm,"sample_id":src["sample_id"],"doc_id":src["doc_id"],"question":src["question"],"question_hash":src["question_hash"],"ordered_pages":src["ordered_pages"],"ordered_png_paths":src["ordered_png_paths"],"page_image_sha256":src["page_image_sha256"],"selected_roi":roi_meta,"input_identity_sha256":ident,"reader_model":cfg["model"]["repository"],"reader_revision":cfg["model"]["revision"],"prompt_sha256":prompt_id,"preregistration_commit":commit,"max_new_tokens":64,"do_sample":False,"qwen_calls":1,"raw_prediction":text,**t,"status":"completed","error":None,"oom":False,"cpu_offload":reader.cpu_offload,"device_map":reader.hf_device_map,"reader_environment":reader.environment,"model_load_telemetry":reader.load_telemetry,"completed_utc":now()}
            row["raw_row_identity"]=canonical_sha({k:row[k] for k in ("arm","sample_id","input_identity_sha256","raw_prediction","status")})
        except Exception as e:
            raise RuntimeError(f"Arm {arm} failed closed at {src['sample_id']}: {type(e).__name__}: {e}")
        finally:
            [im.close() for im in full]; roi.close() if roi else None
        append_jsonl(out,row); existing.append(row)
        if len(existing)%10==0: print({"arm":arm,"completed":len(existing),"total":150},flush=True)
    if len(existing)!=150: raise RuntimeError("incomplete")
    return {"arm":arm,"rows":150,"sha256":sha256_file(out)}

def lock_raw(arm):
    arm=arm.upper(); out=ARM_A_RAW if arm=="A" else ARM_B_RAW; lock=ARM_A_LOCK if arm=="A" else ARM_B_LOCK; rows=read_jsonl(out); cfg=read_json(PREREG)
    if lock.exists() or len(rows)!=150 or len({r["sample_id"] for r in rows})!=150 or any(r["status"]!="completed" or r["qwen_calls"]!=1 for r in rows): raise RuntimeError("cannot lock")
    value={"schema_version":1,"created_utc":now(),"status":"RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION","arm":arm,"logical_predictions":150,"raw_sha256":sha256_file(out),"preregistration_sha256":sha256_file(PREREG),"scientific_config_sha256":cfg["scientific_config_sha256"],"baseline_page_inputs_sha256":sha256_file(R1_RAW),"gold_or_evaluator_loaded_during_generation":False,"git_commit_before_lock":git("rev-parse","HEAD")}
    write_json(lock,value); return value
