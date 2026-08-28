from __future__ import annotations
import math, random, statistics, sys
from collections import defaultdict
from .config import C4_EXTRACTED, C4_RAW, F11O, F12, F12O, OUTPUTS, POPULATION
from .io_utils import read_json, read_jsonl, write_json
sys.path.insert(0,str(F12/"src"))
from f12.scoring import aggregate, score_answer  # noqa: E402

CATS=("single_page","cross_page","text_layout","table","chart_figure")
def inc(r,c): return c in set(r["category_tags"])

def scored(system):
    ext=read_jsonl(C4_EXTRACTED if system=="C4" else F12O/f"f12_{system.lower()}_openai_extracted.jsonl"); pop=read_json(POPULATION)
    if len(ext)!=150: raise RuntimeError(f"{system} extraction incomplete")
    out=[]
    for x,m in zip(ext,pop):
        if x["sample_id"]!=m["sample_id"]: raise RuntimeError("Scoring order mismatch")
        score=score_answer(m["answer"],x["api_extracted_answer"],m["answer_format"])
        out.append({**x,"gold_answer":m["answer"],"answer_format":m["answer_format"],"audited_gold_pages":m["audited_evidence_pages"],"evidence_sources":m["evidence_sources"],"category_tags":m["category_tags"],"official_score":score,"official_acc_positive":score>0})
    return out

def metric(system,rows):
    return {"system":system,"pages":{"C3":3,"C4":4,"C5":5}[system],"overall":aggregate(rows),"categories":{c:aggregate([r for r in rows if inc(r,c)]) for c in CATS},"per_sample":[{"sample_id":r["sample_id"],"doc_id":r["doc_id"],"api_extracted_answer":r["api_extracted_answer"],"gold_answer":r["gold_answer"],"answer_format":r["answer_format"],"official_score":r["official_score"]} for r in rows]}

def boot(ref,cand,name,seed,cluster=False,draws=10000):
    rng=random.Random(seed); idx=list(range(len(ref)))
    def d(ii): return aggregate([cand[i] for i in ii])[name]-aggregate([ref[i] for i in ii])[name]
    vals=[]
    if cluster:
        groups=defaultdict(list)
        for i in idx: groups[ref[i]["doc_id"]].append(i)
        docs=sorted(groups)
        for _ in range(draws): vals.append(d([i for _d in docs for i in groups[docs[rng.randrange(len(docs))]]]))
        clusters=len(docs)
    else:
        for _ in range(draws): vals.append(d([idx[rng.randrange(len(idx))] for _ in idx]))
        clusters=None
    vals.sort(); return {"delta":d(idx),"ci95":[vals[int(.025*draws)],vals[int(.975*draws)]],"draws":draws,"seed":seed,"clusters":clusters}

def mcnemar(ref,cand):
    rescue=sum(a["official_score"]==0 and b["official_score"]>0 for a,b in zip(ref,cand)); reg=sum(a["official_score"]>0 and b["official_score"]==0 for a,b in zip(ref,cand)); n=rescue+reg
    p=1.0 if n==0 else min(1.0,2*sum(math.comb(n,i) for i in range(min(rescue,reg)+1))/2**n)
    return {"rescue":rescue,"regression":reg,"discordant":n,"exact_two_sided_p":p}

def condition(row):
    gold=set(row["audited_gold_pages"]); got=set(row["ordered_pages"]); n=len(gold&got)
    return "NONE" if n==0 else ("COMPLETE" if gold.issubset(got) else "PARTIAL")

def transitions(a,b,an,bn):
    buckets=defaultdict(list); positive={"a_positive_b_zero":0,"b_positive_a_zero":0,"both_positive":0,"both_zero":0}
    for x,y in zip(a,b):
        sx,sy=x["official_score"],y["official_score"]
        key="RESCUE" if sx==0<sy else "REGRESSION" if sx>0==sy else "PARTIAL_IMPROVEMENT" if sy>sx else "PARTIAL_REGRESSION" if 0<sy<sx else "UNCHANGED"
        if sx>0 and sy==0: positive["a_positive_b_zero"]+=1
        elif sy>0 and sx==0: positive["b_positive_a_zero"]+=1
        elif sx>0 and sy>0: positive["both_positive"]+=1
        else: positive["both_zero"]+=1
        added=[p for p in y["ordered_pages"] if p not in x["ordered_pages"]]
        buckets[key].append({"sample_id":x["sample_id"],"doc_id":x["doc_id"],"gold_pages":x["audited_gold_pages"],f"{an}_pages":x["ordered_pages"],f"{bn}_pages":y["ordered_pages"],"added_pages":added,"added_page_contains_gold":bool(set(added)&set(x["audited_gold_pages"])),f"{an}_retrieval_condition":condition(x),f"{bn}_retrieval_condition":condition(y),f"{an}_raw_prediction":x["raw_prediction"],f"{bn}_raw_prediction":y["raw_prediction"],f"{an}_extracted_answer":x["api_extracted_answer"],f"{bn}_extracted_answer":y["api_extracted_answer"],f"{an}_score":sx,f"{bn}_score":sy,f"{an}_latency_ms":x["latency_ms"],f"{bn}_latency_ms":y["latency_ms"]})
    return {"comparison":f"{bn}_vs_{an}","positive_zero_counts":positive,"classes":{k:{"count":len(buckets[k]),"records":buckets[k]} for k in ("RESCUE","REGRESSION","PARTIAL_IMPROVEMENT","PARTIAL_REGRESSION","UNCHANGED")},"association_only":True}

def latency(rows,starts):
    vals=[x["latency_ms"] for x in rows]; vals.sort()
    return {"logical_predictions":150,"unique_reader_calls":sum(not x["prediction_reused"] for x in rows),"reused_calls":sum(x["prediction_reused"] for x in rows),"average_ms":statistics.fmean(vals),"median_ms":statistics.median(vals),"p95_ms":vals[math.ceil(.95*len(vals))-1],"max_ms":max(vals),"peak_cuda_allocated_mb":max(x["cuda_telemetry"]["max_allocated_mb"] for x in rows),"peak_cuda_reserved_mb":max(x["cuda_telemetry"]["max_reserved_mb"] for x in rows),"oom_count":sum(x["oom"] for x in rows),"failure_count":sum(x["status"]!="completed" for x in rows),"process_starts":starts,"restart_count":max(0,starts-1)}

def analyze():
    rows={s:scored(s) for s in ("C3","C4","C5")}; metrics={s:metric(s,rows[s]) for s in rows}
    write_json(OUTPUTS/"pc4_c4_metrics.json",metrics["C4"])
    write_json(OUTPUTS/"pc4_category_metrics.json",{s:metrics[s]["categories"] for s in rows})
    ret=read_json(OUTPUTS/"pc4_c4_retrieval_metrics.json")["selected_budget_table"]
    joint={s:{**ret[s],"acc":metrics[s]["overall"]["acc"],"f1":metrics[s]["overall"]["f1"]} for s in ("C3","C4","C5")}; write_json(OUTPUTS/"pc4_joint_retrieval_qa_table.json",joint)
    conditioned={}
    for s in rows:
        conditioned[s]={c:aggregate([r for r in rows[s] if condition(r)==c]) for c in ("NONE","PARTIAL","COMPLETE")}
    conditioned["definitions"]={"NONE":"no audited evidence page retrieved","PARTIAL":"some but not all audited pages retrieved","COMPLETE":"all audited pages retrieved"}; conditioned["descriptive_only"]=True
    write_json(OUTPUTS/"pc4_retrieval_conditioned_qa.json",conditioned)
    t34=transitions(rows["C3"],rows["C4"],"C3","C4"); t45=transitions(rows["C4"],rows["C5"],"C4","C5")
    t34["context_burden_candidate_label"]="C3_TO_C4_CONTEXT_BURDEN_CANDIDATES"; t34["expansion_benefit_candidate_label"]="C3_TO_C4_EXPANSION_BENEFIT_CANDIDATES"
    write_json(OUTPUTS/"pc4_c3_c4_transitions.json",t34); write_json(OUTPUTS/"pc4_c4_c5_transitions.json",t45)
    sig={"scientific_status":"EXPLORATORY / POST-HOC","paired":{"C4_minus_C3":{m:boot(rows["C3"],rows["C4"],m,20260825) for m in ("acc","f1")},"C4_minus_C5":{m:boot(rows["C5"],rows["C4"],m,20260825) for m in ("acc","f1")}},"document_cluster":{"C4_minus_C3":{m:boot(rows["C3"],rows["C4"],m,20260826,True) for m in ("acc","f1")},"C4_minus_C5":{m:boot(rows["C5"],rows["C4"],m,20260826,True) for m in ("acc","f1")}},"mcnemar":{"C4_vs_C3":mcnemar(rows["C3"],rows["C4"]),"C4_vs_C5":mcnemar(rows["C5"],rows["C4"])} }; write_json(OUTPUTS/"pc4_significance.json",sig)
    frozen_res=read_json(F12O/"f12_resource_telemetry.json"); events=read_jsonl(OUTPUTS/"pc4_generation_runs.jsonl"); starts=sum(x["event"]=="started" for x in events)
    resource={"same_population":True,"hardware_scope":"tested RTX 3060 / Windows WDDM only","C3":{"pages":3,**{k.replace("logical_",""):v for k,v in frozen_res["C3"].items() if k in ("logical_average_reader_ms","logical_median_reader_ms","logical_p95_reader_ms","logical_max_reader_ms")},"peak_cuda_allocated_mb":frozen_res["C3"]["peak_cuda_allocated_mb"],"peak_cuda_reserved_mb":frozen_res["C3"]["peak_cuda_reserved_mb"],"oom_count":frozen_res["C3"]["oom_count"],"failure_count":frozen_res["C3"]["generation_failure_count"],"restart_count":frozen_res["C3"]["restart_count"]},"C4":{"pages":4,**latency(rows["C4"],starts)},"C5":{"pages":5,**{k.replace("logical_",""):v for k,v in frozen_res["C5"].items() if k in ("logical_average_reader_ms","logical_median_reader_ms","logical_p95_reader_ms","logical_max_reader_ms")},"peak_cuda_allocated_mb":frozen_res["C5"]["peak_cuda_allocated_mb"],"peak_cuda_reserved_mb":frozen_res["C5"]["peak_cuda_reserved_mb"],"oom_count":frozen_res["C5"]["oom_count"],"failure_count":frozen_res["C5"]["generation_failure_count"],"restart_count":frozen_res["C5"]["restart_count"]},"wddm_note":frozen_res["environment"]["wddm_note"]}; write_json(OUTPUTS/"pc4_resource_telemetry.json",resource)
    paper={"original_m3docrag":{"pages":4,"reader":"Qwen2-VL-7B"},"pc4":{"pages":4,"reader":"Qwen2.5-VL-3B NF4 Reader64","hardware":"RTX 3060 12GB","population":"final held-out subset"},"improved_comparability":"page-budget structure only","not_apples_to_apples":["reader differs","model version differs","hardware differs","population differs","evaluation implementation/setup may differ"],"absolute_score_reproduction_claim":False}; write_json(OUTPUTS/"pc4_paper_comparability.json",paper)
    c3,c4=metrics["C3"]["overall"],metrics["C4"]["overall"]; r3,r4=ret["C3"],ret["C4"]
    if c4["acc"]>c3["acc"] and c4["f1"]>c3["f1"]: case="CASE_A"
    elif r4["recall"]>r3["recall"] and c4["acc"]<=c3["acc"] and c4["f1"]<=c3["f1"]: case="CASE_B"
    else: case="UNRESOLVED_MIXED_PATTERN"
    deployment={"observed_case":case,"raw_deltas":{"C4_minus_C3_acc":c4["acc"]-c3["acc"],"C4_minus_C3_f1":c4["f1"]-c3["f1"],"C4_minus_C3_recall":r4["recall"]-r3["recall"],"C4_minus_C3_latency_ms":resource["C4"]["average_ms"]-resource["C3"]["average_reader_ms"]},"selection":"DEFERRED","hard_winner_rule":False,"factors_for_next_milestone":["ACC","F1","latency","CUDA allocator telemetry","OOM stability","implementation complexity","citation behavior"]}; write_json(OUTPUTS/"pc4_deployment_evidence.json",deployment)
    return {"rows":rows,"metrics":metrics,"joint":joint,"conditioned":conditioned,"transitions34":t34,"transitions45":t45,"significance":sig,"resource":resource,"paper":paper,"deployment":deployment}
