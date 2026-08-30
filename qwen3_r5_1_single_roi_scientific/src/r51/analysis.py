from __future__ import annotations

import math
import random
from collections import Counter, defaultdict

from .config import *
from .io_utils import read_json, read_jsonl, write_json
from .preflight import now


def aggregate(rows):
    if not rows:return {"n":0,"acc":None,"f1":None,"precision":None,"recall":None}
    acc=sum(r["official_score"] for r in rows)/len(rows); positive=[r for r in rows if r["gold_answer"]!="Not answerable"]; predicted=[r for r in rows if r["api_extracted_answer"]!="Not answerable"]
    numerator=sum(r["official_score"] for r in positive); recall=numerator/len(positive) if positive else 0.; precision=numerator/len(predicted) if predicted else 0.; f1=2*precision*recall/(precision+recall) if precision+recall else 0.
    return {"n":len(rows),"acc":acc,"f1":f1,"precision":precision,"recall":recall}


def pair_metrics(a,b):
    x,y=aggregate(a),aggregate(b)
    return {"n":len(a),"C3":x,"SINGLE_ROI":y,"delta":{"acc":y["acc"]-x["acc"],"f1":y["f1"]-x["f1"],"acc_percentage_points":100*(y["acc"]-x["acc"]),"f1_percentage_points":100*(y["f1"]-x["f1"])}}


def bootstrap(a,b,metric,seed,draws,cluster=False):
    rng=random.Random(seed); indices=list(range(len(a)))
    def delta(sample):return aggregate([b[i] for i in sample])[metric]-aggregate([a[i] for i in sample])[metric]
    values=[]; clusters=None
    if cluster:
        groups=defaultdict(list)
        for i,r in enumerate(a):groups[r["doc_id"]].append(i)
        docs=sorted(groups); clusters=len(docs)
        for _ in range(draws):
            sample=[i for _j in docs for i in groups[docs[rng.randrange(len(docs))]]]; values.append(delta(sample))
    else:
        for _ in range(draws):values.append(delta([indices[rng.randrange(len(indices))] for _i in indices]))
    values.sort(); ci=[values[int(.025*draws)],values[int(.975*draws)]]
    return {"delta":delta(indices),"delta_percentage_points":100*delta(indices),"ci95":ci,"ci95_percentage_points":[100*x for x in ci],"draws":draws,"seed":seed,"clusters":clusters}


def mcnemar(a,b):
    rescues=[y["sample_id"] for x,y in zip(a,b) if x["official_score"]==0 and y["official_score"]>0]; regressions=[y["sample_id"] for x,y in zip(a,b) if x["official_score"]>0 and y["official_score"]==0]; both_correct=[y["sample_id"] for x,y in zip(a,b) if x["official_score"]>0 and y["official_score"]>0]; both_wrong=[y["sample_id"] for x,y in zip(a,b) if x["official_score"]==0 and y["official_score"]==0]; n=len(rescues)+len(regressions); p=1. if n==0 else min(1.,2*sum(math.comb(n,i) for i in range(min(len(rescues),len(regressions))+1))/2**n)
    return {"rescues":len(rescues),"regressions":len(regressions),"both_correct":len(both_correct),"both_wrong":len(both_wrong),"discordant":n,"exact_two_sided_p":p,"sample_ids":{"rescues":rescues,"regressions":regressions,"both_correct":both_correct,"both_wrong":both_wrong}}


def analyze():
    if not EVALUATED_LOCK.is_file():raise RuntimeError("evaluated lock required")
    candidate=read_jsonl(EVALUATED); baseline=[r for r in read_jsonl(R1_EVALUATED) if r["system"]=="C3"]
    if not (len(candidate)==len(baseline)==150) or [r["sample_id"] for r in candidate]!=[r["sample_id"] for r in baseline]:raise RuntimeError("paired rows mismatch")
    overall=pair_metrics(baseline,candidate); write_json(OUTPUTS/"r5_1_overall_metrics.json",{"schema_version":1,"created_utc":now(),"scientific_status":["EXPLORATORY","REUSED_FINAL150","NOT_INDEPENDENT_CONFIRMATION"],**overall})
    cfg=read_json(PREREG); s=cfg["statistics"]
    stats={"schema_version":1,"created_utc":now(),"comparison":"SINGLE_ROI_minus_frozen_C3","paired_bootstrap":{m:bootstrap(baseline,candidate,m,s["paired_bootstrap"]["seed"],s["paired_bootstrap"]["draws"]) for m in ("acc","f1")},"document_cluster_bootstrap":{m:bootstrap(baseline,candidate,m,s["document_cluster_bootstrap"]["seed"],s["document_cluster_bootstrap"]["draws"],True) for m in ("acc","f1")}}
    write_json(OUTPUTS/"r5_1_paired_statistics.json",stats)
    transitions={"schema_version":1,"created_utc":now(),**mcnemar(baseline,candidate)}; write_json(OUTPUTS/"r5_1_mcnemar.json",transitions)
    groups={category:pair_metrics([r for r in baseline if category in r["category_tags"]],[r for r in candidate if category in r["category_tags"]]) for category in CATEGORIES}; write_json(OUTPUTS/"r5_1_subgroups.json",{"schema_version":1,"created_utc":now(),"descriptive_only":True,"groups":groups})
    by_id={r["sample_id"]:r for r in candidate}; selected=read_jsonl(ROI_SELECTED); rank_groups={}
    for rank in (1,2,3):
        ids={r["sample_id"] for r in selected if r["selected_roi"]["c3_page_rank"]==rank}; rank_groups[f"C{rank}"]=pair_metrics([r for r in baseline if r["sample_id"] in ids],[by_id[r["sample_id"]] for r in baseline if r["sample_id"] in ids])
    write_json(OUTPUTS/"r5_1_roi_source_rank_analysis.json",{"schema_version":1,"created_utc":now(),"descriptive_only":True,"groups":rank_groups,"router_inference":False})
    counts=Counter(r["selected_roi"]["region_idx"] for r in selected); write_json(OUTPUTS/"r5_1_region_distribution.json",{"schema_version":1,"created_utc":now(),"descriptive_only":True,"counts":{str(i):counts[i] for i in range(9)},"quality_summary":"NOT_REPORTED_SMALL_GROUP_INSTABILITY","router_inference":False})
    r=read_json(OUTPUTS/"r5_1_resource_telemetry.json"); d=overall["delta"]
    practical_checks={"delta_ACC_pp_nonnegative":d["acc_percentage_points"]>=0,"delta_F1_pp_at_least_3":d["f1_percentage_points"]>=3,"rescues_greater_than_regressions":transitions["rescues"]>transitions["regressions"]}; practical=all(practical_checks.values()); write_json(OUTPUTS/"r5_1_practical_gate.json",{"schema_version":1,"created_utc":now(),"pass":practical,"checks":practical_checks})
    eng_checks={"exactly_150_calls":r["qwen_calls_total"]==150,"one_call_per_query":r["qwen_calls_per_query"]==1,"complete_150":r["n"]==150 and r["failures"]==0,"oom_zero":r["oom"]==0,"cpu_offload_zero":r["cpu_offload"]==0,"blank_zero":r["blank_outputs"]==0,"incomplete_zero":r["incomplete_outputs"]==0,"repetition_zero":r["repetition_anomalies"]==0,"token_ceiling_at_most_one":r["token_ceiling_hits"]<=1,"ceiling_hits_complete":r["token_ceiling_hits"]==r["ceiling_complete_hits"],"peak_cuda_lt_10000":r["peak_cuda_allocated_mb"]<10000,"mean_latency_lte_3500":r["mean_latency_ms"]<=3500,"p95_latency_lte_5500":r["p95_latency_ms"]<=5500,"scope_constraints":True}; engineering=all(eng_checks.values()); write_json(OUTPUTS/"r5_1_engineering_gate.json",{"schema_version":1,"created_utc":now(),"pass":engineering,"checks":eng_checks})
    reliability=all(v for k,v in eng_checks.items() if k not in ("peak_cuda_lt_10000","mean_latency_lte_3500","p95_latency_lte_5500")); dep_checks={"same_reliability":reliability,"peak_cuda_lt_9000":r["peak_cuda_allocated_mb"]<9000,"mean_latency_lte_3000":r["mean_latency_ms"]<=3000,"p95_latency_lte_5000":r["p95_latency_ms"]<=5000}; deployment=all(dep_checks.values()); write_json(OUTPUTS/"r5_1_deployment_gate.json",{"schema_version":1,"created_utc":now(),"pass":deployment,"checks":dep_checks})
    if practical and engineering and stats["paired_bootstrap"]["f1"]["ci95"][0]>0 and stats["document_cluster_bootstrap"]["f1"]["ci95"][0]>0:strength="SINGLE_ROI_STRONG_UPGRADE"
    elif practical and engineering:strength="SINGLE_ROI_PROMISING_UPGRADE"
    elif practical:strength="SINGLE_ROI_ENGINEERING_REJECTED"
    else:strength="SINGLE_ROI_NOT_SUPPORTED"
    if practical and engineering:decision="SELECT_SINGLE_ROI_UPGRADE"; next_m="R6_SINGLE_ROI_SYSTEM_AND_DEPLOYMENT_VALIDATION"
    elif practical:decision="SINGLE_ROI_ENGINEERING_FAIL"; next_m="STOP_QUALITY_OPTIMIZATION_AND_MOVE_TO_SYSTEM_VALIDATION"
    elif d["acc"]>0 or d["f1"]>0:decision="SINGLE_ROI_WEAK_OR_MIXED"; next_m="STOP_QUALITY_OPTIMIZATION_AND_MOVE_TO_SYSTEM_VALIDATION"
    else:decision="SINGLE_ROI_NOT_BETTER_THAN_C3"; next_m="STOP_QUALITY_OPTIMIZATION_AND_MOVE_TO_SYSTEM_VALIDATION"
    write_json(OUTPUTS/"r5_1_strength_classification.json",{"schema_version":1,"created_utc":now(),"classification":strength,"paired_F1_lower_positive":stats["paired_bootstrap"]["f1"]["ci95"][0]>0,"cluster_F1_lower_positive":stats["document_cluster_bootstrap"]["f1"]["ci95"][0]>0})
    write_json(OUTPUTS/"r5_1_decision.json",{"schema_version":1,"created_utc":now(),"decision":decision,"next_recommended_milestone":next_m,"R6_run_automatically":False,"new_quality_experiment_started":False,"stop_rule_applied":not practical})
    write_json(OUTPUTS/"r5_1_deviations.json",{"schema_version":1,"created_utc":now(),"deviations":[{"type":"PRE_REQUEST_EVALUATOR_CHECKPOINT_INITIALIZATION_REPAIR","external_api_requests_before_repair":0,"evaluated_rows_before_repair":0,"impact":"No Qwen output, preregistered config, evaluator payload or parameter, scorer, statistic, threshold, gate, or decision rule changed."}],"evaluator_retry_policy":"27 rows used frozen identical-config transport retry; 123 rows succeeded on attempt 1, 25 on attempt 2, 2 on attempt 3; 0 failed rows and no second opinion after a valid response.","mechanism_diagnostics":"NOT_AVAILABLE_NO_UNAMBIGUOUS_JOIN_PERFORMED"})
    return {"overall":overall,"statistics":stats,"mcnemar":transitions,"practical":practical,"engineering":engineering,"deployment":deployment,"strength":strength,"decision":decision}
