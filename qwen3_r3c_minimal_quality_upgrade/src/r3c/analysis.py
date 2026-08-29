import math,random,statistics
from collections import defaultdict
from .config import *
from .io_utils import *
def agg(rows):
    n=len(rows); acc=sum(r["official_score"] for r in rows)/n; pos=[r for r in rows if r["gold_answer"]!="Not answerable"]; pred=[r for r in rows if r["api_extracted_answer"]!="Not answerable"]; num=sum(r["official_score"] for r in pos); rec=num/len(pos) if pos else 0; prec=num/len(pred) if pred else 0; f=2*prec*rec/(prec+rec) if prec+rec else 0; return {"n":n,"acc":acc,"f1":f,"precision":prec,"recall":rec}
def boot(ref,cand,metric,seed,cluster=False):
    rng=random.Random(seed); groups=defaultdict(list)
    for i,r in enumerate(ref): groups[r["doc_id"]].append(i)
    docs=sorted(groups); vals=[]
    def d(ix): return agg([cand[i] for i in ix])[metric]-agg([ref[i] for i in ix])[metric]
    for _ in range(10000):
        ix=[i for doc in [docs[rng.randrange(len(docs))] for _x in docs] for i in groups[doc]] if cluster else [rng.randrange(len(ref)) for _x in ref]; vals.append(d(ix))
    vals.sort(); return {"delta":d(list(range(len(ref)))),"ci95":[vals[250],vals[9750]],"draws":10000,"seed":seed,"clusters":len(docs) if cluster else None}
def mc(ref,cand):
    rescue=sum(a["official_score"]==0 and b["official_score"]>0 for a,b in zip(ref,cand)); reg=sum(a["official_score"]>0 and b["official_score"]==0 for a,b in zip(ref,cand)); n=rescue+reg; p=1 if not n else min(1,2*sum(math.comb(n,i) for i in range(min(rescue,reg)+1))/2**n); return {"rescue":rescue,"regression":reg,"discordant":n,"exact_two_sided_p":p,"both_correct":sum(a["official_score"]>0 and b["official_score"]>0 for a,b in zip(ref,cand)),"both_wrong":sum(a["official_score"]==0 and b["official_score"]==0 for a,b in zip(ref,cand))}
def comparison(name,ref,cand,path):
    rm,cm=agg(ref),agg(cand); out={"comparison":name,"reference":rm,"candidate":cm,"delta":{"acc":cm["acc"]-rm["acc"],"f1":cm["f1"]-rm["f1"]},"paired_bootstrap":{m:boot(ref,cand,m,20260825) for m in ("acc","f1")},"document_cluster_bootstrap":{m:boot(ref,cand,m,20260826,True) for m in ("acc","f1")},"mcnemar":mc(ref,cand)}; write_json(path,out); return out
def analyze():
    lock=read_json(EVAL_LOCK)
    if sha256_file(EXTRACTED)!=lock["evaluated_sha256"]: raise RuntimeError("evaluated drift")
    base=[r for r in read_jsonl(R1_EXTRACTED) if r["system"]=="C3"]; ev=read_jsonl(EXTRACTED); a=[r for r in ev if r["arm"]=="A"]; b=[r for r in ev if r["arm"]=="B"]
    ids=[r["sample_id"] for r in base]
    if not(len(base)==len(a)==len(b)==150) or ids != [r["sample_id"] for r in a] or ids != [r["sample_id"] for r in b]: raise RuntimeError("alignment")
    av=comparison("Arm A minus baseline",base,a,OUTPUTS/"r3c_arm_a_vs_baseline_stats.json"); bv=comparison("Arm B minus baseline",base,b,OUTPUTS/"r3c_arm_b_vs_baseline_stats.json"); ab=comparison("Arm A minus Arm B",b,a,OUTPUTS/"r3c_arm_a_vs_arm_b_stats.json")
    metrics={"baseline":agg(base),"arm_a":agg(a),"arm_b":agg(b),"arm_a_minus_baseline":av["delta"],"arm_b_minus_baseline":bv["delta"],"arm_a_minus_arm_b":ab["delta"]}; write_json(OUTPUTS/"r3c_metrics.json",metrics)
    sub={"descriptive_only":True,"categories_overlap":True,"by_category":{}}
    for cat in CATEGORIES:
        sets=[[r for r in x if cat in r["category_tags"]] for x in (base,a,b)]; ms=[agg(x) for x in sets]; sub["by_category"][cat]={"baseline":ms[0],"arm_a":ms[1],"arm_b":ms[2],"arm_a_delta":{"acc":ms[1]["acc"]-ms[0]["acc"],"f1":ms[1]["f1"]-ms[0]["f1"]},"arm_b_delta":{"acc":ms[2]["acc"]-ms[0]["acc"],"f1":ms[2]["f1"]-ms[0]["f1"]}}
    write_json(OUTPUTS/"r3c_subgroups.json",sub)
    def resource(rows,roi=False):
        lat=[r["latency_ms"] for r in rows]; d={"mean_latency_ms":statistics.fmean(lat),"median_latency_ms":statistics.median(lat),"p95_latency_ms":sorted(lat)[math.ceil(.95*len(lat))-1],"max_latency_ms":max(lat),"peak_cuda_allocated_mb":max(r["cuda_allocated_mb"] for r in rows),"peak_cuda_reserved_mb":max(r["cuda_reserved_mb"] for r in rows),"oom":sum(r["oom"] for r in rows),"cpu_offload":any(r["cpu_offload"] for r in rows),"qwen_calls_per_query":1}; return d
    ra,rb=resource(a,True),resource(b); cache=read_json(CACHE_MANIFEST); scores=[r["region_scoring_ms"] for r in read_jsonl(SELECTED)]; ra["mean_region_scoring_ms"]=statistics.fmean(scores); ra["p95_region_scoring_ms"]=sorted(scores)[142]
    eng_a=ra["oom"]==0 and not ra["cpu_offload"] and ra["mean_latency_ms"]<=3000 and ra["p95_latency_ms"]<=5000 and ra["peak_cuda_allocated_mb"]<10000; eng_b=rb["oom"]==0 and not rb["cpu_offload"] and rb["mean_latency_ms"]<=3000 and rb["p95_latency_ms"]<=5000
    telemetry={"common_frozen_c3":"not rerun","arm_a":ra,"arm_b":rb,"offline_roi":{"unique_pages":cache["unique_pages"],"unique_tiles":cache["unique_tiles"],"embedding_elapsed_ms":cache["embedding_elapsed_ms"],"logical_cache_storage_bytes":cache["logical_cache_storage_bytes"],"new_cache_storage_bytes":cache["new_cache_storage_bytes"]},"engineering_pass":{"arm_a":eng_a,"arm_b":eng_b},"cuda_note":"allocator telemetry is not physical VRAM"}; write_json(OUTPUTS/"r3c_resource_telemetry.json",telemetry)
    write_json(OUTPUTS/"r3c_complexity_summary.json",{"arm_a":"new offline tiles/cache + query MaxSim + one image + one Qwen call","arm_b":"prompt-only + same C3 images + one Qwen call","default_if_close":"Arm B"})
    def classify(st,eng):
        practical=st["delta"]["acc"]>=0 and st["delta"]["f1"]>=.03 and st["mcnemar"]["rescue"]>st["mcnemar"]["regression"]
        strong=practical and eng and any(st["paired_bootstrap"][m]["ci95"][0]>0 for m in ("acc","f1")); return practical,("STRONG_UPGRADE" if strong else "PROMISING_BUT_UNCERTAIN" if practical and eng else "ENGINEERING_REJECTED" if practical else "NOT_SUPPORTED")
    pa,ca=classify(av,eng_a); pb,cb=classify(bv,eng_b); ea=pa and eng_a; eb=pb and eng_b
    if ea and not eb: dec="SELECT_SINGLE_ROI_UPGRADE"
    elif eb and not ea: dec="SELECT_PROMPT_ONLY_UPGRADE"
    elif ea and eb: dec="SELECT_SINGLE_ROI_UPGRADE" if metrics["arm_a_minus_arm_b"]["f1"]>=.02 and metrics["arm_a"]["acc"]>=metrics["arm_b"]["acc"] else "SELECT_PROMPT_ONLY_UPGRADE"
    else: dec="NO_UPGRADE_JUSTIFIED"
    decision={"arm_a":{"practical_pass":pa,"engineering_pass":eng_a,"classification":ca},"arm_b":{"practical_pass":pb,"engineering_pass":eng_b,"classification":cb},"direct_override":{"arm_a_f1_minus_b_gte_0_02":metrics["arm_a_minus_arm_b"]["f1"]>=.02,"arm_a_acc_gte_b":metrics["arm_a"]["acc"]>=metrics["arm_b"]["acc"]},"decision":dec,"combine":False}; write_json(OUTPUTS/"r3c_decision.json",decision); return decision
