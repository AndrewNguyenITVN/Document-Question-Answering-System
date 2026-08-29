import math
import random
import statistics
from collections import defaultdict
from .config import *
from .io_utils import read_json, read_jsonl, sha256_file, write_json

def aggregate(rows):
    if not rows: return {"n":0,"acc":None,"f1":None,"precision":None,"recall":None}
    acc = sum(float(r["official_score"]) for r in rows) / len(rows)
    positive = [r for r in rows if r["gold_answer"] != "Not answerable"]
    predicted = [r for r in rows if r["api_extracted_answer"] != "Not answerable"]
    numerator = sum(float(r["official_score"]) for r in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted) if predicted else 0.0
    f1 = 2*precision*recall/(precision+recall) if precision+recall else 0.0
    return {"n":len(rows),"acc":acc,"f1":f1,"precision":precision,"recall":recall}

def bootstrap(ref, cand, metric, seed, draws, cluster=False):
    rng = random.Random(seed); indices = list(range(len(ref)))
    def delta(sample): return aggregate([cand[i] for i in sample])[metric] - aggregate([ref[i] for i in sample])[metric]
    vals=[]; clusters=None
    if cluster:
        groups=defaultdict(list)
        for i,row in enumerate(ref): groups[row["doc_id"]].append(i)
        docs=sorted(groups); clusters=len(docs)
        for _ in range(draws):
            selected=[docs[rng.randrange(len(docs))] for _d in docs]
            vals.append(delta([i for doc in selected for i in groups[doc]]))
    else:
        for _ in range(draws): vals.append(delta([indices[rng.randrange(len(indices))] for _i in indices]))
    vals.sort()
    return {"delta":delta(indices),"ci95":[vals[int(.025*draws)],vals[int(.975*draws)]],"draws":draws,"seed":seed,"clusters":clusters}

def mcnemar(ref,cand):
    rescue=sum(a["official_score"]==0 and b["official_score"]>0 for a,b in zip(ref,cand))
    regression=sum(a["official_score"]>0 and b["official_score"]==0 for a,b in zip(ref,cand))
    n=rescue+regression
    p=1.0 if n==0 else min(1.0, 2*sum(math.comb(n,i) for i in range(min(rescue,regression)+1))/2**n)
    return {"rescue":rescue,"regression":regression,"discordant":n,"exact_two_sided_p":p}

def analyze():
    lock=read_json(EVALUATED_LOCK)
    if lock["status"]!="LOCKED" or sha256_file(EXTRACTED)!=lock["extracted_predictions_sha256"]: raise RuntimeError("Evaluated lock mismatch")
    baseline, arm = read_jsonl(R2_BASELINE), read_jsonl(EXTRACTED)
    if len(baseline)!=150 or len(arm)!=150 or [r["sample_id"] for r in baseline]!=[r["sample_id"] for r in arm]: raise RuntimeError("Paired population mismatch")
    bm, am=aggregate(baseline),aggregate(arm); delta={"acc":am["acc"]-bm["acc"],"f1":am["f1"]-bm["f1"]}
    metrics={"schema_version":1,"comparison":"AUTO-ROI Arm A minus frozen R2 Gold-page Oracle","baseline":bm,"arm_a":am,"arm_a_minus_baseline":delta}
    write_json(OUTPUTS/"r3b_a_metrics.json",metrics)
    sub={"categories_overlap":True,"descriptive_only":True,"significance_tests":False,"by_category":{}}
    for cat in CATEGORIES:
        br=[r for r in baseline if cat in r["category_tags"]]; ar=[r for r in arm if cat in r["category_tags"]]
        if [r["sample_id"] for r in br]!=[r["sample_id"] for r in ar]: raise RuntimeError(f"Subgroup mismatch {cat}")
        b,a=aggregate(br),aggregate(ar); sub["by_category"][cat]={"baseline":b,"arm_a":a,"arm_a_minus_baseline":{"acc":a["acc"]-b["acc"],"f1":a["f1"]-b["f1"]}}
    write_json(OUTPUTS/"r3b_a_subgroups.json",sub)
    stats={"comparison":"AUTO-ROI Arm A minus frozen R2 Gold-page Oracle","paired_bootstrap":{m:bootstrap(baseline,arm,m,20260825,10000) for m in ("acc","f1")},"document_cluster_bootstrap":{m:bootstrap(baseline,arm,m,20260826,10000,True) for m in ("acc","f1")},"mcnemar":mcnemar(baseline,arm)}
    write_json(OUTPUTS/"r3b_a_paired_statistics.json",stats)
    zero=[(b,a) for b,a in zip(baseline,arm) if b["official_score"]==0]
    transitions={"baseline_oracle_score_zero_count":len(zero),"oracle95":{"rescued_to_score_gt_zero":sum(a["official_score"]>0 for b,a in zero),"still_score_zero":sum(a["official_score"]==0 for b,a in zero),"partial_improvement_0_lt_score_lt_1":sum(0<a["official_score"]<1 for b,a in zero),"partial_degradation":0,"partial_degradation_note":"Not mathematically possible from a baseline score of zero."},"all_150_binary":{"baseline_correct_arm_a_wrong":sum(b["official_score"]>0 and a["official_score"]==0 for b,a in zip(baseline,arm)),"baseline_wrong_arm_a_correct":sum(b["official_score"]==0 and a["official_score"]>0 for b,a in zip(baseline,arm)),"both_correct":sum(b["official_score"]>0 and a["official_score"]>0 for b,a in zip(baseline,arm)),"both_wrong":sum(b["official_score"]==0 and a["official_score"]==0 for b,a in zip(baseline,arm))},"all_150_score_change":{"improved":sum(a["official_score"]>b["official_score"] for b,a in zip(baseline,arm)),"degraded":sum(a["official_score"]<b["official_score"] for b,a in zip(baseline,arm)),"unchanged":sum(a["official_score"]==b["official_score"] for b,a in zip(baseline,arm))}}
    if len(zero)!=95: raise RuntimeError(f"Expected Oracle95, found {len(zero)}")
    write_json(OUTPUTS/"r3b_a_oracle95_transitions.json",transitions)
    lat=[float(r["latency_ms"]) for r in arm]; selected=read_jsonl(SELECTED_REGIONS); score_lat=[float(r["region_scoring_ms"]) for r in selected]; inherited=read_json(R3A_TELEMETRY)
    resource={"label":"resource telemetry inherited from original frozen Arm A execution","no_rerun_for_telemetry":True,"generation":{"mean_latency_ms":statistics.fmean(lat),"median_latency_ms":statistics.median(lat),"p95_latency_ms":sorted(lat)[math.ceil(.95*len(lat))-1],"max_latency_ms":max(lat),"peak_cuda_allocated_mb":max(float(r["cuda_allocated_mb"]) for r in arm),"peak_cuda_reserved_mb":max(float(r["cuda_reserved_mb"]) for r in arm),"cpu_offload":any(bool(r["cpu_offload"]) for r in arm),"oom_count":sum(bool(r["oom"]) for r in arm),"failure_count":sum(r["status"]!="completed" for r in arm),"qwen_calls":sum(int(r["qwen_calls"]) for r in arm)},"region_scoring":{"mean_latency_ms":statistics.fmean(score_lat),"median_latency_ms":statistics.median(score_lat),"p95_latency_ms":sorted(score_lat)[math.ceil(.95*len(score_lat))-1],"source_rows":len(score_lat),"original_pipeline_total_elapsed_ms":inherited["colpali"]["elapsed_ms"]},"offline_roi_preparation":{"render_elapsed_ms":inherited["rendering"]["elapsed_ms"],"rendered_unique_pages":inherited["rendering"]["unique_audited_pages"],"encoded_unique_tiles":inherited["colpali"]["encoded_unique_tiles"]},"interpretation":"CUDA allocator telemetry is not physical dedicated VRAM.","new_execution":{"qwen_generation":0,"colpali":0,"pdf_render":0,"roi_recomputation":0}}
    write_json(OUTPUTS/"r3b_a_resource_summary.json",resource)
    mc=stats["mcnemar"]; paired=stats["paired_bootstrap"]
    strong=delta["acc"]>=0 and delta["f1"]>=.03 and mc["rescue"]>mc["regression"] and any(paired[m]["ci95"][0]>0 for m in ("acc","f1"))
    if strong: decision,next_step="AUTO_ROI_SIGNAL_SUPPORTED","R3C_C3_SINGLE_ROI_DIAGNOSTIC"
    elif delta["acc"]>=0 and delta["f1"]>0: decision,next_step="AUTO_ROI_WEAK_SIGNAL","ONE_CALL_EVIDENCE_FOCUSED_REASONING_DIAGNOSTIC"
    elif (delta["acc"]>0 and delta["f1"]<0) or (delta["acc"]<0 and delta["f1"]>0): decision,next_step="AUTO_ROI_MIXED_TRADEOFF","ONE_CALL_EVIDENCE_FOCUSED_REASONING_DIAGNOSTIC"
    else: decision,next_step="AUTO_ROI_NOT_SUPPORTED","ONE_CALL_EVIDENCE_FOCUSED_REASONING_DIAGNOSTIC"
    gate={"delta_acc_gte_0":delta["acc"]>=0,"delta_f1_gte_0_03":delta["f1"]>=.03,"rescues_gt_regressions":mc["rescue"]>mc["regression"],"at_least_one_paired_ci_fully_above_zero":any(paired[m]["ci95"][0]>0 for m in ("acc","f1"))}
    immediate = "RECOMMEND_R3C_DESIGN_ONLY" if strong else ("STOP_AND_REVIEW_COST_BENEFIT" if decision == "AUTO_ROI_WEAK_SIGNAL" else "STOP_ROI_RESEARCH_FOR_NOW")
    decision_doc={"decision":decision,"protocol_recommendation":immediate,"next_recommended_milestone":next_step,"execute_automatically":False,"strong_gate":gate,"all_strong_conditions_met":all(gate.values()),"interpretation":"Fine-grained high-resolution localization is actionable only when the correct source pages are already available." if strong else "The tested frozen AUTO-ROI design does not satisfy the strong actionable-signal gate.","production_c3_roi_validated":False}
    write_json(OUTPUTS/"r3b_a_decision.json",decision_doc)
    return {"metrics":metrics,"statistics":stats,"transitions":transitions,"decision":decision_doc}
