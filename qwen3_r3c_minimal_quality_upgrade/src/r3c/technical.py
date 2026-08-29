import math,sys,time
from pathlib import Path
from PIL import Image
from .config import *
from .io_utils import *
from .prompts import arm_a_messages,arm_b_messages,prompt_b_sha

def cfg():
    return {"quantization":{"load_in_4bit":True,"bnb_4bit_quant_type":"nf4","bnb_4bit_use_double_quant":True,"bnb_4bit_compute_dtype":"bfloat16"},"reader":{"dtype":"bfloat16","device_map":"auto","attn_implementation":"sdpa","batch_size":1,"processor":{"min_pixels":200704,"max_pixels":401408},"max_new_tokens":64,"do_sample":False}}
def _reader():
    sys.path.insert(0,str(R3A/"src")); from r3a.reader import R3AReader
    return R3AReader(cfg(),read_json(R1_MODEL)["snapshot_path"])
def _open(paths): return [Image.open(Path(p)).convert("RGB") for p in paths]
def run_gates():
    import fitz
    val=read_jsonl(VALIDATION_C3)[:10]; final_ids={r["sample_id"] for r in read_jsonl(R1_RAW)}
    if len(val)!=10 or any(r["sample_id"] in final_ids for r in val): raise RuntimeError("validation gate population invalid")
    reader=_reader(); b=[]
    for r in val:
        paths=[x["image_path"] for x in r["page_images"]]; images=_open(paths)
        try: text,t=reader.generate(arm_b_messages(r["question"],images),64)
        finally:
            for im in images: im.close()
        low=text.lower(); final="final answer:" in low; repetition=any(low.count(token)>12 for token in set(low.split()) if len(token)>2)
        b.append({"sample_id":r["sample_id"],"raw_output":text,"generation_tokens":t["generation_tokens"],"reached_final_answer":final,"pathological_repetition":repetition,"one_qwen_call":True,"oom":False,"cpu_offload":reader.cpu_offload,**t})
    bpass=all(x["reached_final_answer"] and not x["pathological_repetition"] and not x["oom"] and not x["cpu_offload"] for x in b)
    write_json(ARM_B_GATE,{"schema_version":1,"created_utc":now(),"status":"PASS" if bpass else "FAIL_CLOSED","population":"first 10 deterministic v22 validation C3; document-disjoint/non-final150","technical_only":True,"acc_f1_calculated":False,"gold_inspected":False,"prompt_sha256":prompt_b_sha(),"cases":b})
    if not bpass: raise RuntimeError("Arm B technical gate failed closed")
    a=[]; fdir=CACHE/"feasibility"; fdir.mkdir(parents=True,exist_ok=True)
    for r in val[:3]:
        pdf=PDF_ROOT/r["doc_id"]; idx=r["ordered_pages"][0]
        with fitz.open(pdf) as doc: pix=doc.load_page(idx).get_pixmap(matrix=fitz.Matrix(4,4),alpha=False); full=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        boxes=__import__("r3c.roi",fromlist=["bounds"]).bounds(full.width,full.height); roi=full.crop(tuple(boxes[4])); rp=fdir/f"{r['sample_id']}.png"; roi.save(rp); full.close()
        images=_open([x["image_path"] for x in r["page_images"]]); roi_im=Image.open(rp).convert("RGB")
        try: text,t=reader.generate(arm_a_messages(r["question"],images,roi_im,{"c3_page_rank":1}),64)
        finally:
            roi_im.close(); [im.close() for im in images]
        a.append({"sample_id":r["sample_id"],"raw_output":text,"one_qwen_call":True,"oom":False,"cpu_offload":reader.cpu_offload,**t})
    apass=all(not x["oom"] and not x["cpu_offload"] for x in a)
    write_json(ARM_A_FEASIBILITY,{"schema_version":1,"created_utc":now(),"status":"PASS" if apass else "ARM_A_ENGINEERING_INFEASIBLE","population":"first 3 deterministic non-final150 validation C3","technical_only":True,"acc_f1_calculated":False,"gold_inspected":False,"cases":a,"model_load_telemetry":reader.load_telemetry,"reader_environment":reader.environment})
    if not apass: raise RuntimeError("Arm A infeasible")
    return {"arm_a":"PASS","arm_b":"PASS"}
