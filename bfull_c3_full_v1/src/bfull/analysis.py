from __future__ import annotations
import math,random,statistics,sys
from collections import defaultdict
from .config import EXPOSURE,EXTRACTED,F12,FINAL150,OUTPUTS,RANKINGS,RAW
from .dataset import gold_samples
from .io_utils import read_json,read_jsonl,write_json
sys.path.insert(0,str(F12/"src"))
from f12.scoring import aggregate,score_answer  # noqa:E402

def tags(row):
    out=set()
    if len(row["raw_evidence_pages"])>1: out.add("cross_page")
    elif len(row["raw_evidence_pages"])==1: out.add("single_page")
    src=" ".join(row["evidence_sources"]).lower()
    if "table" in src: out.add("table")
    if "chart" in src or "figure" in src: out.add("chart_figure")
    if "text" in src or "layout" in src: out.add("text_layout")
    return out
def scored_rows():
    ext=read_jsonl(EXTRACTED); gold=gold_samples()
    if len(ext)!=1091: raise RuntimeError("Extraction incomplete")
    out=[]
    for x,g in zip(ext,gold):
        if x["sample_id"]!=g["sample_id"]: raise RuntimeError("Gold order mismatch")
        score=score_answer(g["answer"],x["api_extracted_answer"],g["answer_format"]); out.append({**x,**g,"gold_answer":g["answer"],"official_score":score,"category_tags":sorted(tags(g))})
    return out
def summarize(rows): return aggregate(rows)
def _stat(indices,rows,metric):
    sub=[rows[i] for i in indices]
    return aggregate(sub)[metric]
def bootstrap(rows,metric,seed,cluster=False,draws=10000):
    rng=random.Random(seed); idx=list(range(len(rows))); vals=[]
    if cluster:
        groups=defaultdict(list)
        for i,r in enumerate(rows): groups[r["doc_id"]].append(i)
        docs=sorted(groups)
        for _ in range(draws): vals.append(_stat([i for _d in docs for i in groups[docs[rng.randrange(len(docs))]]],rows,metric))
        clusters=len(docs)
    else:
        for _ in range(draws): vals.append(_stat([idx[rng.randrange(len(idx))] for _ in idx],rows,metric))
        clusters=None
    vals.sort(); return {"estimate":aggregate(rows)[metric],"ci95":[vals[int(.025*draws)],vals[int(.975*draws)]],"draws":draws,"seed":seed,"clusters":clusters}
def percentile(vals,p): return sorted(vals)[math.ceil(p*len(vals))-1]
def analyze():
    rows=scored_rows(); answerable=[r for r in rows if r["answerable"]]; unanswerable=[r for r in rows if not r["answerable"]]
    overall=summarize(rows); ans=summarize(answerable); unans=summarize(unanswerable)
    metrics={"scientific_status":"SECONDARY / POST-CONFIRMATORY","system":"frozen C3 only","overall":overall,"per_sample":[{"sample_id":r["sample_id"],"doc_id":r["doc_id"],"answerable":r["answerable"],"gold_answer":r["gold_answer"],"api_extracted_answer":r["api_extracted_answer"],"official_score":r["official_score"]} for r in rows],"full_dataset_retrieval_gold_metrics":"NOT_REPORTED_BY_DESIGN"}; write_json(OUTPUTS/"bfull_c3_metrics.json",metrics)
    answerability={"overall":overall,"answerable":ans,"unanswerable":unans,"unanswerable_not_answerable_prediction_rate":sum(r["api_extracted_answer"]=="Not answerable" for r in unanswerable)/len(unanswerable),"rate_label":"descriptive normalized prediction rate"}; write_json(OUTPUTS/"bfull_answerability_metrics.json",answerability)
    categories={c:summarize([r for r in answerable if c in r["category_tags"]]) for c in ("single_page","cross_page","text_layout","table","chart_figure")}; categories["population"]="answerable only"; categories["categories_may_overlap"]=True; categories["page_number_conversion_used"]=False; write_json(OUTPUTS/"bfull_category_metrics.json",categories)
    exposure=read_json(EXPOSURE); exposed_docs={x["doc_id"] for x in exposure["records"]}; exp=[r for r in rows if r["doc_id"] in exposed_docs]; unexp=[r for r in rows if r["doc_id"] not in exposed_docs]; exposure_out={"status":"DESCRIPTIVE ONLY","registry_sha256":exposure["registry_canonical_sha256"],"classification_unit":"document-level membership in frozen exposure registry","previously_exposed":{"documents":len({r['doc_id'] for r in exp}),**summarize(exp)},"previously_unexposed_at_development_time":{"documents":len({r['doc_id'] for r in unexp}),**summarize(unexp)},"new_split_created":False,"samples_excluded":False}; write_json(OUTPUTS/"bfull_exposure_diagnostic.json",exposure_out)
    bydoc=defaultdict(list)
    for r in rows: bydoc[r["doc_id"]].append(r)
    docs=[]
    for doc,rr in bydoc.items(): docs.append({"doc_id":doc,**summarize(rr),"positive_score_answers":sum(x["official_score"]>0 for x in rr)})
    docs.sort(key=lambda x:(x["acc"],x["f1"],x["doc_id"])); counts=[len(x) for x in bydoc.values()]; robustness={"documents":len(docs),"qa_per_pdf":{"min":min(counts),"mean":statistics.fmean(counts),"median":statistics.median(counts),"max":max(counts)},"document_macro_acc":statistics.fmean(x["acc"] for x in docs),"document_macro_f1":statistics.fmean(x["f1"] for x in docs),"zero_correct_documents":sum(x["positive_score_answers"]==0 for x in docs),"at_least_one_correct_documents":sum(x["positive_score_answers"]>0 for x in docs),"worst_documents":docs[:20],"all_documents":docs,"descriptive_only":True,"used_for_tuning":False}; write_json(OUTPUTS/"bfull_document_robustness.json",robustness)
    raw=read_jsonl(RAW); rankings=read_jsonl(RANKINGS); cache=read_json(OUTPUTS/"bfull_colpali_cache_manifest.json"); runs=read_jsonl(OUTPUTS/"bfull_generation_runs.jsonl"); lat=[x["latency_ms"] for x in raw]; query=[x["query_and_scoring_ms"] for x in rankings]; tokens=[x["generation_tokens"] for x in raw]
    resource={"logical_qa":1091,"completed":sum(x["status"]=="completed" for x in raw),"failures":sum(x["status"]!="completed" for x in raw),"oom":sum(x["oom"] for x in raw),"restart_count":max(0,sum(x["event"]=="started" for x in runs)-1),"reader_latency_ms":{"mean":statistics.fmean(lat),"median":statistics.median(lat),"p95":percentile(lat,.95),"p99":percentile(lat,.99),"max":max(lat)},"retrieval_query_latency_ms":{"mean":statistics.fmean(query),"median":statistics.median(query),"p95":percentile(query,.95),"max":max(query)},"output_tokens":{"mean":statistics.fmean(tokens),"median":statistics.median(tokens),"p95":percentile(tokens,.95),"p99":percentile(tokens,.99),"max":max(tokens)},"peak_cuda_allocated_mb":max(x["cuda_telemetry"]["max_allocated_mb"] for x in raw),"peak_cuda_reserved_mb":max(x["cuda_telemetry"]["max_reserved_mb"] for x in raw),"document_indexing":{"documents":135,"cache_hit_documents":cache["cache_hit_documents"],"cache_miss_documents":cache["cache_miss_documents"],"cache_hit_rate":cache["cache_hit_documents"]/135,"total_render_seconds":cache["total_render_ms"]/1000,"total_embedding_seconds":cache["total_embedding_ms"]/1000,"cache_size_bytes":cache["cache_bytes"],"cold_generated_documents":cache["cache_miss_documents"]},"cold_vs_warm":{"cold_document_cost":"render_ms + embedding_ms persisted per document","warm_cached_query_cost_ms":statistics.fmean(query)},"wddm_caveat":"CUDA allocator values are not physical dedicated-VRAM measurements under Windows WDDM."}; write_json(OUTPUTS/"bfull_resource_telemetry.json",resource)
    boot={"status":"SECONDARY ABSOLUTE-PERFORMANCE UNCERTAINTY","qa_bootstrap":{},"document_cluster_bootstrap":{}}
    groups={"overall":rows,"answerable":answerable,"unanswerable":unanswerable}
    for name,rr in groups.items():
        boot["qa_bootstrap"][name]={m:bootstrap(rr,m,20260825) for m in ("acc","f1")}; boot["document_cluster_bootstrap"][name]={m:bootstrap(rr,m,20260826,True) for m in ("acc","f1")}
    write_json(OUTPUTS/"bfull_bootstrap.json",boot)
    final=read_json(OUTPUTS.parent.parent/"f12_final_reader64_test"/"outputs"/"f12_c3_metrics.json")["overall"]
    context={"comparison":"DESCRIPTIVE ONLY; populations differ and are not independent","rows":[{"population":"Final150","status":"confirmatory held-out answerable","n":150,"acc":final["acc"],"f1":final["f1"]},{"population":"BFULL answerable","status":"secondary full benchmark","n":len(answerable),"acc":ans["acc"],"f1":ans["f1"]},{"population":"BFULL overall","status":"secondary full benchmark","n":1091,"acc":overall["acc"],"f1":overall["f1"]}]}; write_json(OUTPUTS/"bfull_final150_context.json",context)
    return {"rows":rows,"metrics":metrics,"answerability":answerability,"categories":categories,"exposure":exposure_out,"robustness":robustness,"resource":resource,"bootstrap":boot,"context":context}
