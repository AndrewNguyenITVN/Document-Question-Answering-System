import math,sys,time
from collections import defaultdict
from pathlib import Path
from PIL import Image
from .config import *
from .io_utils import *

def bounds(w,h):
    ww,hh=math.floor(w*.5),math.floor(h*.5); return [[math.floor(x*(w-ww)),math.floor(y*(h-hh)),math.floor(x*(w-ww))+ww,math.floor(y*(h-hh))+hh] for y in (0,.5,1) for x in (0,.5,1)]

def render_regions():
    import fitz
    pages=read_jsonl(PAGE_MANIFEST); old={}
    if R3A_CANDIDATES.is_file():
        for row in read_jsonl(R3A_CANDIDATES):
            for c in row["candidates"]: old[(c["doc_id"],c["page_idx"],c["region_idx"])]=c
    rows=[]; reused=0; created=0; started=time.perf_counter()
    for n,page in enumerate(pages,1):
        pdf=Path(page["pdf_path"]); target=CACHE/"roi_288dpi"/canonical_sha({"doc":page["doc_id"]})[:16]/f"page_{page['page_idx']:04d}"; target.mkdir(parents=True,exist_ok=True)
        with fitz.open(pdf) as doc:
            pix=doc.load_page(page["page_idx"]).get_pixmap(matrix=fitz.Matrix(4,4),alpha=False); full=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        candidates=[]
        for i,box in enumerate(bounds(full.width,full.height)):
            prior=old.get((page["doc_id"],page["page_idx"],i)); use_prior=bool(prior and prior.get("pdf_sha256")==page["pdf_sha256"] and prior.get("dpi")==288 and prior.get("render_size")==[full.width,full.height] and prior.get("crop_coordinates_px")==box and Path(prior["crop_path"]).is_file() and sha256_file(prior["crop_path"])==prior["crop_sha256"])
            if use_prior:
                path=Path(prior["crop_path"]); digest=prior["crop_sha256"]; origin="R3A_EXACT_COMPATIBLE_REUSE"; reused+=1
            else:
                path=target/f"region_{i:02d}.png"
                if not path.is_file(): crop=full.crop(tuple(box)); crop.save(path,format="PNG",compress_level=6); crop.close()
                digest=sha256_file(path); origin="R3C_NEW_RENDER"; created+=1
            c={"doc_id":page["doc_id"],"pdf_path":str(pdf),"pdf_sha256":page["pdf_sha256"],"page_idx":page["page_idx"],"dpi":288,"render_size":[full.width,full.height],"region_idx":i,"crop_coordinates_px":box,"crop_path":str(path.resolve()),"crop_sha256":digest,"artifact_origin":origin,"render_implementation":"PyMuPDF fitz.Matrix(4,4), alpha=False; Pillow PNG compress_level=6"}
            c["candidate_identity_sha256"]=canonical_sha({k:c[k] for k in ("pdf_sha256","page_idx","dpi","render_size","region_idx","crop_coordinates_px","crop_sha256")}); candidates.append(c)
        full.close(); rows.append({"doc_id":page["doc_id"],"page_idx":page["page_idx"],"candidate_count":9,"candidates":candidates})
        if n%25==0 or n==len(pages): print({"rendered":n,"total":len(pages)},flush=True)
    write_jsonl(REGION_MANIFEST,rows); return {"unique_pages":len(rows),"tiles":len(rows)*9,"reused_tiles":reused,"new_tiles":created,"render_elapsed_ms":round((time.perf_counter()-started)*1000,2),"sha256":sha256_file(REGION_MANIFEST)}

def _snapshot(repo,rev):
    p=Path.home()/".cache"/"huggingface"/"hub"/("models--"+repo.replace("/","--"))/"snapshots"/rev
    if not p.is_dir(): raise RuntimeError(f"missing snapshot {p}")
    return p

def score_select():
    upstream=WORKSPACE/"b1_m3docrag_test"/"upstream"/"src"; sys.path.insert(0,str(upstream)) if str(upstream) not in sys.path else None
    import torch
    from transformers.utils import logging as hf_logging
    hf_logging.set_verbosity_error()
    from m3docrag.retrieval.colpali import ColPaliRetrievalModel
    regions=read_jsonl(REGION_MANIFEST); by_page={(r["doc_id"],r["page_idx"]):r["candidates"] for r in regions}; unique={c["crop_sha256"]:c for r in regions for c in r["candidates"]}
    retriever=ColPaliRetrievalModel(backbone_name_or_path=str(_snapshot("vidore/colpaligemma-3b-pt-448-base",COLPALI_BACKBONE_REV)),adapter_name_or_path=str(_snapshot("vidore/colpali-v1.2",COLPALI_ADAPTER_REV)),dtype=torch.bfloat16); retriever.model.eval().to("cuda")
    embdir=CACHE/"roi_embeddings"; embdir.mkdir(parents=True,exist_ok=True); entries=[]; reused=0; embedded=0; embed_start=time.perf_counter()
    for n,(digest,c) in enumerate(sorted(unique.items()),1):
        own=embdir/f"{digest}.pt"; old=R3A_EMBEDDINGS/f"{digest}.pt"
        if own.is_file(): ep=own; origin="R3C_EXISTING"
        elif old.is_file(): ep=old; origin="R3A_EXACT_HASH_REUSE"; reused+=1
        else:
            with Image.open(c["crop_path"]) as im: e=retriever.encode_images([im.convert("RGB")],batch_size=1,to_cpu=True,use_tqdm=False)
            torch.save(e[0].detach().cpu(),own); ep=own; origin="R3C_NEW"; embedded+=1
        entries.append({"crop_sha256":digest,"embedding_path":str(ep.resolve()),"embedding_size_bytes":ep.stat().st_size,"origin":origin})
        if n%100==0 or n==len(unique): print({"embedded":n,"total":len(unique),"new":embedded},flush=True)
    emap={e["crop_sha256"]:e for e in entries}; raw=read_jsonl(R1_RAW); selected=[]; score_lat=[]
    for n,row in enumerate(raw,1):
        started=time.perf_counter(); candidates=[]
        for rank,idx in enumerate(row["ordered_pages"],1): candidates += [{**c,"c3_page_rank":rank} for c in by_page[(row["doc_id"],idx)]]
        query=retriever.encode_queries([row["question"]],batch_size=1,to_cpu=True); docs=[torch.load(emap[c["crop_sha256"]]["embedding_path"],map_location="cpu",weights_only=True) for c in candidates]; scores=retriever.processor.score_multi_vector(query,docs)[0].detach().float().cpu().tolist()
        ranked=[{**c,"maxsim_score":float(s)} for c,s in zip(candidates,scores)]; ranked.sort(key=lambda x:(-x["maxsim_score"],x["c3_page_rank"],x["region_idx"])); choice=ranked[0]; ms=round((time.perf_counter()-started)*1000,2); score_lat.append(ms)
        selected.append({"sample_id":row["sample_id"],"doc_id":row["doc_id"],"question_hash":row["question_hash"],"ordered_c3_pages":row["ordered_pages"],"selected_count":1,"selected_roi":choice,"region_scoring_ms":ms,"tie_break":"MaxSim desc, C3 rank asc, region_idx asc"})
        if n%10==0: print({"scored":n,"total":150},flush=True)
    write_jsonl(SELECTED,selected); cache={"schema_version":1,"created_utc":now(),"status":"LOCKED_BEFORE_FINAL150","backbone":{"repository":"vidore/colpaligemma-3b-pt-448-base","revision":COLPALI_BACKBONE_REV},"adapter":{"repository":"vidore/colpali-v1.2","revision":COLPALI_ADAPTER_REV},"scoring":"multi-vector MaxSim","unique_pages":len(regions),"unique_tiles":len(unique),"reused_embeddings":sum(e["origin"]=="R3A_EXACT_HASH_REUSE" for e in entries),"r3c_owned_embeddings":sum(e["origin"]!="R3A_EXACT_HASH_REUSE" for e in entries),"embedded_this_invocation":embedded,"logical_cache_storage_bytes":sum(e["embedding_size_bytes"] for e in entries),"new_cache_storage_bytes":sum(e["embedding_size_bytes"] for e in entries if e["origin"]!="R3A_EXACT_HASH_REUSE"),"embedding_elapsed_ms":round((time.perf_counter()-embed_start)*1000,2),"region_manifest_sha256":sha256_file(REGION_MANIFEST),"selected_sha256":sha256_file(SELECTED),"entries_canonical_sha256":canonical_sha(entries),"peak_cuda_allocated_mb":round(torch.cuda.max_memory_allocated()/1024**2,2),"peak_cuda_reserved_mb":round(torch.cuda.max_memory_reserved()/1024**2,2)}
    write_json(CACHE_MANIFEST,cache); return cache
