from __future__ import annotations
import json,sys,time
from datetime import datetime,timezone
from pathlib import Path
from .config import B1,CACHE,F11,OUTPUTS,PAGE_INPUTS,PDFS,RANKINGS,cfg
from .dataset import blind_samples,verify_dataset
from .frozen import git,verify
from .io_utils import append_jsonl,canonical_sha,read_json,read_jsonl,sha256_file,write_json

sys.path.insert(0,str(B1/"src"))
from b1_m3docrag.colpali_runtime import ColPaliRuntime  # noqa:E402
from b1_m3docrag.pages import load_page_metadata,render_pdf  # noqa:E402

LOCAL_PAGES=CACHE/"pages_144dpi"; LOCAL_EMBED=CACHE/"colpali"
SOURCE_PAIRS=[("f11-final-retrieval-v1",F11/"cache"/"pages_144dpi",F11/"cache"/"colpali"),("b1-pages-only",B1/"cache"/"pages",B1/"cache"/"colpali"),("bfull-local",LOCAL_PAGES,LOCAL_EMBED)]

def _valid_pages(root,doc,pdf_sha):
    p=root/doc/"metadata.json"
    if not p.is_file(): return None
    try: m=read_json(p)
    except Exception: return None
    if m.get("source_sha256")!=pdf_sha or m.get("dpi")!=144 or m.get("page_index_convention")!="zero-based PDF page index": return None
    if not m.get("pages") or len(m["pages"])!=m.get("number_of_pages"): return None
    if any(x.get("page_idx")!=i or x.get("image_path")!=f"page_{i:04d}.png" or not (root/doc/x["image_path"]).is_file() for i,x in enumerate(m["pages"])): return None
    return m
def _valid_embed(root,doc,page_count,c):
    mp=root/doc/"metadata.json"; ep=root/doc/"embeddings.pt"
    if not mp.is_file() or not ep.is_file(): return None
    try:m=read_json(mp)
    except Exception:return None
    r=c["retriever"]
    exact=m.get("model_name")==r["backbone"] and m.get("adapter_name")==r["adapter"] and m.get("number_of_pages")==page_count and m.get("backbone_revision")==r["backbone_revision"] and m.get("adapter_revision")==r["adapter_revision"] and m.get("render_dpi")==144
    return m if exact else None
def _patch_local_meta(doc,pdf_sha,page_count,c):
    p=LOCAL_EMBED/doc/"metadata.json"; m=read_json(p); r=c["retriever"]
    m.update({"model_name":r["backbone"],"adapter_name":r["adapter"],"pdf_sha256":pdf_sha,"number_of_pages":page_count,"backbone_revision":r["backbone_revision"],"adapter_revision":r["adapter_revision"],"render_dpi":144,"processor_configuration_sha256":canonical_sha({"backbone":r["backbone"],"adapter":r["adapter"]}),"scoring_configuration_sha256":canonical_sha({"scoring":r["scoring"],"tie_break":r["tie_break"]}),"embedding_schema_version":1})
    m["cache_identity_sha256"]=canonical_sha({k:m[k] for k in ("doc_id","pdf_sha256","number_of_pages","render_dpi","backbone_revision","adapter_revision","processor_configuration_sha256","scoring_configuration_sha256","embedding_schema_version")}); write_json(p,m); return m

def ensure_doc(doc,runtime,manifest):
    c=cfg(); pdf=PDFS/doc; pdf_sha=sha256_file(pdf); started=time.perf_counter(); page_root=None; page_meta=None; render_hit=False; render_source=None
    for name,pr,_ in SOURCE_PAIRS:
        m=_valid_pages(pr,doc,pdf_sha)
        if m is not None: page_root,page_meta,render_hit,render_source=pr,m,True,name; break
    render_ms=0.0
    if page_meta is None:
        t=time.perf_counter(); page_meta=render_pdf(pdf,doc,LOCAL_PAGES,dpi=144,force=False); render_ms=(time.perf_counter()-t)*1000; page_root=LOCAL_PAGES; render_source="bfull-generated"
    embed_root=None; embed_meta=None; embed_hit=False; embed_source=None
    for name,_,er in SOURCE_PAIRS:
        m=_valid_embed(er,doc,int(page_meta["number_of_pages"]),c)
        if m is not None: embed_root,embed_meta,embed_hit,embed_source=er,m,True,name; break
    embedding_ms=0.0
    if embed_meta is None:
        meta=runtime.embed_document(doc,page_root,LOCAL_EMBED,batch_size=1,force=True); embedding_ms=float(meta["elapsed_ms"]); embed_meta=_patch_local_meta(doc,pdf_sha,int(page_meta["number_of_pages"]),c); embed_root=LOCAL_EMBED; embed_source="bfull-generated"
    identity={"document_id":doc,"pdf_sha256":pdf_sha,"page_count":int(page_meta["number_of_pages"]),"render_dpi":144,"colpali_backbone_revision":c["retriever"]["backbone_revision"],"colpali_adapter_revision":c["retriever"]["adapter_revision"],"processor_configuration_sha256":canonical_sha({"backbone":c["retriever"]["backbone"],"adapter":c["retriever"]["adapter"]}),"scoring_configuration_sha256":canonical_sha({"scoring":c["retriever"]["scoring"],"tie_break":c["retriever"]["tie_break"]}),"embedding_schema_version":1}
    rec={**identity,"cache_identity_sha256":canonical_sha(identity),"page_root":str(page_root.resolve()),"embedding_root":str(embed_root.resolve()),"page_metadata_sha256":sha256_file(page_root/doc/"metadata.json"),"embedding_metadata_sha256":sha256_file(embed_root/doc/"metadata.json"),"embedding_sha256":sha256_file(embed_root/doc/"embeddings.pt"),"embedding_shape":embed_meta["embedding_shape"],"render_cache_hit":render_hit,"embedding_cache_hit":embed_hit,"cache_hit":render_hit and embed_hit,"cache_miss":not(render_hit and embed_hit),"cache_source":{"pages":render_source,"embedding":embed_source},"render_ms":round(render_ms,2),"embedding_ms":round(embedding_ms,2),"warm_prepare_ms":round((time.perf_counter()-started)*1000,2),"cache_bytes":(embed_root/doc/"embeddings.pt").stat().st_size}
    manifest[doc]=rec; write_json(OUTPUTS/"bfull_colpali_cache_manifest.json",{"schema_version":1,"documents":list(manifest.values()),"documents_complete":len(manifest),"identity_validation":"exact","stale_cache_reused":False}); return rec

def run():
    frozen=verify(); dataset=verify_dataset(); c=cfg(); samples=blind_samples(); old_r=read_jsonl(RANKINGS); old_p=read_jsonl(PAGE_INPUTS)
    if len(old_r)!=len(old_p): raise RuntimeError("Ranking/page checkpoint length mismatch")
    for i,(r,p,s) in enumerate(zip(old_r,old_p,samples)):
        if r["sample_id"]!=s["sample_id"] or p["sample_id"]!=s["sample_id"]: raise RuntimeError(f"Checkpoint order mismatch {i}")
    existing_manifest=read_json(OUTPUTS/"bfull_colpali_cache_manifest.json") if (OUTPUTS/"bfull_colpali_cache_manifest.json").exists() else {"documents":[]}; manifest={x["document_id"]:x for x in existing_manifest.get("documents",[])}
    hf=Path.home()/".cache"/"huggingface"/"hub"
    backbone=hf/"models--vidore--colpaligemma-3b-pt-448-base"/"snapshots"/c["retriever"]["backbone_revision"]
    adapter=hf/"models--vidore--colpali-v1.2"/"snapshots"/c["retriever"]["adapter_revision"]
    if not backbone.is_dir() or not adapter.is_dir(): raise RuntimeError("Pinned ColPali snapshots are not available locally")
    runtime=ColPaliRuntime(str(backbone),str(adapter)); import torch
    image_hashes={}; docs={}
    for index,s in enumerate(samples[len(old_r):],start=len(old_r)):
        doc=s["doc_id"]
        rec=docs.get(doc)
        if rec is None:
            # Revalidate every reused cache against the current frozen identity.
            rec=ensure_doc(doc,runtime,manifest); docs[doc]=rec
        emb=torch.load(Path(rec["embedding_root"])/doc/"embeddings.pt",map_location="cpu",weights_only=True); started=time.perf_counter(); q=runtime.retriever.encode_queries([s["question"]],batch_size=1,to_cpu=True); scores=runtime.retriever.processor.score_multi_vector(q,[emb[i] for i in range(emb.shape[0])])[0]; values=[float(x) for x in scores.tolist()]; order=sorted(range(len(values)),key=lambda p:(-values[p],p)); query_ms=(time.perf_counter()-started)*1000
        if sorted(order)!=list(range(int(rec["page_count"]))): raise RuntimeError(f"Incomplete ranking {s['sample_id']}")
        ranking={**s,"pdf_sha256":rec["pdf_sha256"],"page_count":rec["page_count"],"ordered_pages":order,"scores":[values[p] for p in order],"ranking_sha256":canonical_sha({"ordered_pages":order,"scores":[values[p] for p in order]}),"retriever_configuration_sha256":canonical_sha(c["retriever"]),"query_and_scoring_ms":round(query_ms,2),"closed_document":True,"gold_accessed":False}
        top=order[:3]; paths=[]; hashes=[]
        for p in top:
            path=Path(rec["page_root"])/doc/f"page_{p:04d}.png"; digest=image_hashes.setdefault(str(path),sha256_file(path)); paths.append(str(path.resolve())); hashes.append(digest)
        identity=canonical_sha({"sample_id":s["sample_id"],"question":s["question"],"ordered_pages":top,"ordered_png_sha256":hashes,"reader_config_sha256":c["reader"]["reader_config_sha256"],"reader_prompt_sha256":c["reader"]["reader_prompt_sha256"]})
        page={**s,"system":"C3","ordered_pages":top,"ordered_png_paths":paths,"page_image_sha256":hashes,"page_set_sha256":canonical_sha({"ordered_pages":top,"ordered_png_sha256":hashes}),"reader_input_identity":identity,"source_ranking_sha256":ranking["ranking_sha256"],"gold_accessed":False}
        append_jsonl(RANKINGS,ranking); append_jsonl(PAGE_INPUTS,page)
        if (index+1)%250==0 or index+1==1091: print(json.dumps({"rankings":index+1,"documents_cached":len(manifest)}),flush=True)
    rankings=read_jsonl(RANKINGS); pages=read_jsonl(PAGE_INPUTS)
    if len(rankings)!=1091 or len(pages)!=1091: raise RuntimeError("BFULL retrieval incomplete")
    if [x["sample_id"] for x in rankings]!=[x["sample_id"] for x in samples]: raise RuntimeError("BFULL order mismatch")
    cache=read_json(OUTPUTS/"bfull_colpali_cache_manifest.json"); cache["documents"]=sorted(cache["documents"],key=lambda x:sorted({s["doc_id"] for s in samples}).index(x["document_id"])); cache.update({"documents_complete":len(cache["documents"]),"expected_documents":135,"cache_hit_documents":sum(x["cache_hit"] for x in cache["documents"]),"cache_miss_documents":sum(x["cache_miss"] for x in cache["documents"]),"total_render_ms":sum(x["render_ms"] for x in cache["documents"]),"total_embedding_ms":sum(x["embedding_ms"] for x in cache["documents"]),"cache_bytes":sum(x["cache_bytes"] for x in cache["documents"])}); write_json(OUTPUTS/"bfull_colpali_cache_manifest.json",cache)
    return {"dataset":dataset,"frozen":frozen,"rankings":1091,"documents":135,"ranking_sha256":sha256_file(RANKINGS),"page_inputs_sha256":sha256_file(PAGE_INPUTS),"cache_hits":cache["cache_hit_documents"],"cache_misses":cache["cache_miss_documents"]}

def lock_retrieval():
    verify(); rows=read_jsonl(RANKINGS); pages=read_jsonl(PAGE_INPUTS); ds=read_json(OUTPUTS/"bfull_dataset_verification.json")
    if len(rows)!=1091 or len(pages)!=1091: raise RuntimeError("Cannot lock incomplete retrieval")
    lock={"status":"BFULL_RETRIEVAL_LOCKED_BEFORE_READER","created_utc":datetime.now(timezone.utc).isoformat(),"deployment_tag":"deployment-c3-freeze-v1","deployment_tag_commit":git("rev-list","-n","1","deployment-c3-freeze-v1"),"dataset_revision":cfg()["dataset"]["revision"],"dataset_verification_sha256":sha256_file(OUTPUTS/"bfull_dataset_verification.json"),"full_rankings_sha256":sha256_file(RANKINGS),"c3_page_inputs_sha256":sha256_file(PAGE_INPUTS),"cache_manifest_sha256":sha256_file(OUTPUTS/"bfull_colpali_cache_manifest.json"),"retriever_configuration_sha256":canonical_sha(cfg()["retriever"]),"rows":1091,"documents":135,"gold_answers_loaded":False,"gold_evidence_loaded":False,"full_retrieval_gold_metrics":"NOT_REPORTED_BY_DESIGN","git_commit_before_lock":git("rev-parse","HEAD")}; write_json(OUTPUTS/"BFULL_RETRIEVAL_LOCK.json",lock); return lock
