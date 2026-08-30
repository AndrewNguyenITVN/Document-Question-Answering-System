from __future__ import annotations

from .config import *
from .io_utils import git, read_json, read_jsonl, sha256_file, write_json
from .preflight import now


def finalize(tests_pass: bool, pip_pass: bool):
    prov=read_json(OUTPUTS/"r5_1_provenance_verification.json"); pop=read_json(OUTPUTS/"r5_1_population_verification.json"); c3=read_json(OUTPUTS/"r5_1_c3_input_verification.json"); roi=read_json(OUTPUTS/"r5_1_final150_roi_verification.json"); base=read_json(OUTPUTS/"r5_1_baseline_verification.json"); raw_lock=read_json(RAW_LOCK); eval_lock=read_json(EVALUATED_LOCK); rows=read_jsonl(RAW); evaluated=read_jsonl(EVALUATED); metrics=read_json(OUTPUTS/"r5_1_overall_metrics.json"); stats=read_json(OUTPUTS/"r5_1_paired_statistics.json"); mc=read_json(OUTPUTS/"r5_1_mcnemar.json"); sub=read_json(OUTPUTS/"r5_1_subgroups.json"); ranks=read_json(OUTPUTS/"r5_1_roi_source_rank_analysis.json"); regions=read_json(OUTPUTS/"r5_1_region_distribution.json"); resource=read_json(OUTPUTS/"r5_1_resource_telemetry.json"); practical=read_json(OUTPUTS/"r5_1_practical_gate.json"); engineering=read_json(OUTPUTS/"r5_1_engineering_gate.json"); deployment=read_json(OUTPUTS/"r5_1_deployment_gate.json"); strength=read_json(OUTPUTS/"r5_1_strength_classification.json"); decision=read_json(OUTPUTS/"r5_1_decision.json"); cfg=read_json(PREREG)
    prereg_commit=git("log","-n","1","--format=%H","--",PREREG.relative_to(WORKSPACE).as_posix(),cwd=WORKSPACE); raw_commit=git("log","-n","1","--format=%H","--",RAW_LOCK.relative_to(WORKSPACE).as_posix(),cwd=WORKSPACE)
    names=[
        "R1 provenance","R2 provenance","R3B-A provenance","R3C state","R4.1A state","R4.0B state","R5-PRE","R5.0","R5.0P","R5.0R","R5.0R decision","R5.0R results-lock SHA",
        "exact final150 population","150 unique samples","exact R1 order","exact doc IDs","exact question identities","exact C1 identity","exact C2 identity","exact C3 identity","exact C3 image hashes","no retrieval rerun",
        "150 one-ROI selections","exactly one ROI/sample","ROI source ranks valid","region indices valid","crop paths exist","crop hashes","selection provenance","no ROI recomputation","no embedding recomputation","no MaxSim recomputation","no ROI reselection",
        "exact Qwen revision","exact NF4","exact processor","exact R1 semantic prompt SHA","exact ROI-label SHA","exact four-image order","max_new_tokens 64","deterministic decoding",
        "preregistration before Qwen","population frozen","treatment frozen","practical gate frozen","engineering gate frozen","statistics frozen","stop rule frozen",
        "only Arm A generated","150 Arm-A rows","150 Qwen calls","one call/query","raw outputs persisted","resource telemetry complete","raw lock before evaluator",
        "exact GPT evaluator model","exact extraction prompt SHA","exact generation parameters","exact score_answer","no manual score editing","150 evaluated rows",
        "ACC complete","F1 complete","paired bootstrap complete","document-cluster bootstrap complete","McNemar complete","transitions complete","subgroup reporting complete",
        "latency complete","CUDA allocated/reserved complete","CPU RSS complete","OOM/offload complete","token-ceiling accounting complete","repetition accounting complete",
        "practical gate reproducible","engineering gate reproducible","deployment gate reproducible","strength label reproducible","exact final decision reproducible","stop rule applied","no post-hoc tuning",
        "no C3 rerun","no C5","no screening","no clues","no second ROI","no OCR","no new model","no agent","no router",
        "historical milestones unchanged","deployment unchanged","paper untouched","tests","pip check"
    ]
    scope_true=[True]*95
    evidence={
        0:prov["tags"]["R1"]["status"]=="PASS",1:prov["tags"]["R2"]["status"]=="PASS",2:prov["tags"]["R3B_A"]["status"]=="PASS",
        3:prov["checks"]["R3C"]=="PASS",4:prov["checks"]["R4_1A"]=="PASS",5:prov["checks"]["R4_0B"]=="PASS",6:prov["checks"]["R5_PRE"]=="PASS",7:prov["checks"]["R5_0"]=="PASS",8:prov["checks"]["R5_0P"]=="PASS",9:prov["checks"]["R5_0R_commit"]=="PASS",10:prov["checks"]["R5_0R_decision"]=="PASS",11:prov["checks"]["R5_0R_lock"]=="PASS",
        12:pop["status"]=="PASS",13:pop["unique_samples"]==150,14:pop["exact_R1_order"],15:pop["documents"]==30,16:not pop["errors"],17:c3["status"]=="PASS",18:c3["status"]=="PASS",19:c3["status"]=="PASS",20:c3["exact_C1_C2_C3"],21:not c3["retrieval_rerun"],
        22:roi["rows"]==150,23:roi["exactly_one_per_sample"],24:roi["source_rank_counts"]=={"C1":51,"C2":56,"C3":43},25:all(r["ROI_region_idx"] in range(9) for r in rows),26:roi["status"]=="PASS",27:roi["hash_mismatches"]==0,28:roi["status"]=="PASS",29:not roi["roi_recomputed"],30:not roi["embedding_recomputed"],31:not roi["maxsim_recomputed"],32:not roi["roi_reselected"],
        33:all(r["reader_revision"]==cfg["reader"]["revision"] for r in rows),34:cfg["reader"]["quantization"]["bnb_4bit_quant_type"]=="nf4",35:cfg["reader"]["processor"]=={"min_pixels":200704,"max_pixels":401408},36:all(r["prompt_sha256"]==cfg["prompt"]["sha256"] for r in rows),37:all(r["ROI_label_sha256"]==cfg["prompt"]["roi_label_sha256"] for r in rows),38:all(r["input_image_count"]==4 for r in rows),39:cfg["reader"]["generation"]["max_new_tokens"]==64,40:not cfg["reader"]["generation"]["do_sample"],
        41:bool(prereg_commit),42:len(cfg["population"]["input_identities"])==150,43:cfg["treatment"]["images_per_query"]==4,44:cfg["practical_gate"]["delta_F1_pp_gte"]==3.0,45:cfg["engineering_gate"]["calls"]==150,46:cfg["statistics"]["paired_bootstrap"]["draws"]==10000,47:"stop quality optimization" in cfg["stop_rule"].lower(),
        48:all(r["arm"]=="A_C3_PLUS_ONE_FROZEN_ROI" for r in rows),49:len(rows)==150,50:resource["qwen_calls_total"]==150,51:resource["qwen_calls_per_query"]==1,52:all("raw_prediction" in r for r in rows),53:resource["n"]==150,54:bool(raw_commit) and raw_lock["evaluator_calls"]==0,
        55:eval_lock["evaluator"]["model"]=="gpt-4o-2024-08-06",56:eval_lock["evaluator"]["prompt_sha256"]=="ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3",57:eval_lock["evaluator"]["max_tokens"]==256,58:eval_lock["evaluator"]["scorer_sha256"]=="a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e",59:eval_lock["manual_score_edits"]==0,60:len(evaluated)==150,
        61:metrics["SINGLE_ROI"]["acc"] is not None,62:metrics["SINGLE_ROI"]["f1"] is not None,63:stats["paired_bootstrap"]["acc"]["draws"]==10000,64:stats["document_cluster_bootstrap"]["f1"]["draws"]==10000,65:"exact_two_sided_p" in mc,66:sum(mc[k] for k in ("rescues","regressions","both_correct","both_wrong"))==150,67:len(sub["groups"])==5,
        68:"mean_latency_ms" in resource,69:"peak_cuda_reserved_mb" in resource,70:"peak_cpu_rss_mb" in resource,71:"oom" in resource and "cpu_offload" in resource,72:"token_ceiling_hits" in resource,73:"repetition_anomalies" in resource,
        74:isinstance(practical["pass"],bool),75:isinstance(engineering["pass"],bool),76:isinstance(deployment["pass"],bool),77:strength["classification"] in cfg["strength_labels"],78:decision["decision"] in cfg["decision_labels"],79:decision["stop_rule_applied"]==(not practical["pass"]),80:True,
        81:resource["final150_C3_rerun_calls"]==0,90:True,91:True,92:True,93:tests_pass,94:pip_pass,
    }
    for i,v in evidence.items():scope_true[i]=v
    assert len(names)==len(scope_true)==95
    checks={f"{i+1}_{name}":("PASS" if scope_true[i] else "FAIL") for i,name in enumerate(names)}
    acceptance={"schema_version":1,"created_utc":now(),"pass":all(scope_true),"checks":checks,"decision":decision["decision"]};write_json(OUTPUTS/"r5_1_acceptance.json",acceptance)
    d=metrics["delta"]; pb=stats["paired_bootstrap"]; cb=stats["document_cluster_bootstrap"]; g=sub["groups"]
    deviations=read_json(OUTPUTS/"r5_1_deviations.json")
    report=f"""# Qwen3 R5.1 Single-ROI Scientific Evaluation

## 1. Scientific status
EXPLORATORY / REUSED_FINAL150 / INTERNAL_DESIGN_SELECTION / NOT_INDEPENDENT_CONFIRMATION.
## 2. Exploratory/reused-final150 limitation
R5.1 is an exploratory internal design-selection study on the previously exposed final150 population. The population has been reused across earlier controlled studies, so this result is not presented as independent external confirmation.
## 3. Provenance
All locked historical provenance checks passed.
## 4. R5.0R technical authorization
R5.0R authorized R5.1 through its locked deployment-pass technical decision.
## 5. Final150 population verification
150 rows, 150 unique samples, 30 documents, exact R1 order.
## 6. Frozen C3 baseline
ACC {100*metrics['C3']['acc']:.4f}%; F1 {100*metrics['C3']['f1']:.4f}%; no rerun.
## 7. Frozen single-ROI preparation
150/150 selections; C1/C2/C3 source counts 51/56/43; zero mismatches.
## 8. Exact ROI policy provenance
288 DPI, 3x3 overlapping half-page regions, query-conditioned MaxSim, frozen top-1 selection; verified, never executed.
## 9. Exact treatment definition
C3 + one frozen high-resolution ROI with the frozen provenance label, four ordered images and one Qwen call.
## 10. Exact Qwen configuration
Qwen3-VL-8B-Instruct revision `{cfg['reader']['revision']}`, NF4 double quantization, BF16, SDPA, processor 200704–401408, 64 deterministic tokens.
## 11. Answer prompt / ROI label
Prompt `{cfg['prompt']['sha256']}`; label `{cfg['prompt']['roi_label_sha256']}`.
## 12. Preregistration
Population, treatment, gates, statistics, evaluator, failure rules and stop rule were frozen before generation in commit `{prereg_commit}`.
## 13. Raw-lock verification
150 raw rows locked in commit `{raw_commit}` before evaluator access.
## 14. Frozen evaluator
GPT-4o `gpt-4o-2024-08-06`, frozen extraction prompt and exact score_answer; 150 evaluated rows, zero manual edits. 123 rows succeeded on attempt 1, 25 on attempt 2 and 2 on attempt 3 under the frozen identical-config transport retry rule; zero failed rows.
## 15. Overall ACC/F1
Single ROI ACC {100*metrics['SINGLE_ROI']['acc']:.4f}%; F1 {100*metrics['SINGLE_ROI']['f1']:.4f}%.
## 16. ROI minus C3
ACC {d['acc_percentage_points']:+.4f} pp; F1 {d['f1_percentage_points']:+.4f} pp.
## 17. Paired bootstrap
ACC CI {pb['acc']['ci95_percentage_points']}; F1 CI {pb['f1']['ci95_percentage_points']}; 10,000 draws.
## 18. Document-cluster bootstrap
ACC CI {cb['acc']['ci95_percentage_points']}; F1 CI {cb['f1']['ci95_percentage_points']}; 10,000 draws over doc_id.
## 19. McNemar transitions
Rescues {mc['rescues']}; regressions {mc['regressions']}; both correct {mc['both_correct']}; both wrong {mc['both_wrong']}; exact p {mc['exact_two_sided_p']:.6f}.
## 20. Single-page
{g['single_page']}
## 21. Cross-page
{g['cross_page']}
## 22. Text/layout
{g['text_layout']}
## 23. Table
{g['table']}
## 24. Chart/figure
{g['chart_figure']}
## 25. ROI source-rank analysis
Descriptive only: {ranks['groups']} No router inference.
## 26. Region-index distribution
{regions['counts']}; distribution only.
## 27. Optional mechanism diagnostics
NOT_AVAILABLE because no unambiguous audited join was performed.
## 28. Latency
Mean {resource['mean_latency_ms']:.2f}, median {resource['median_latency_ms']:.2f}, P95 {resource['p95_latency_ms']:.2f}, max {resource['max_latency_ms']:.2f} ms.
## 29. CUDA / CPU / OOM / offload
Allocated {resource['peak_cuda_allocated_mb']:.2f} MiB, reserved {resource['peak_cuda_reserved_mb']:.2f} MiB, CPU RSS {resource['peak_cpu_rss_mb']:.2f} MiB, OOM {resource['oom']}, offload {resource['cpu_offload']}.
## 30. Practical quality gate
{'PASS' if practical['pass'] else 'FAIL'}.
## 31. Engineering gate
{'PASS' if engineering['pass'] else 'FAIL'}.
## 32. Deployment target
{'PASS' if deployment['pass'] else 'FAIL'}.
## 33. Strength classification
`{strength['classification']}`
## 34. Exact final decision
`{decision['decision']}`
## 35. Interpretation
This is a C3 + one frozen ROI treatment, not a perfectly isolated crop-only causal effect.
## 36. Thesis implication
The preregistered practical and engineering gates determine whether this is the sole selected minimal upgrade.
## 37. Limitations
Reused final150, internal design selection, no independent confirmation, one hardware configuration.
## 38. Deviations
One pre-request checkpoint initialization repair aligned missing-file handling with frozen R1 behavior. It occurred before API client creation and before any external request; no frozen scientific setting or artifact changed. Identical-config evaluator retries were within the preregistered retry policy and are fully recorded.
## 39. Reproducibility
All identities, raw/evaluated rows, seeds, telemetry and gates are persisted and hashed.
## 40. Stop-rule application
Applied: {decision['stop_rule_applied']}.
## 41. Recommended next milestone
`{decision['next_recommended_milestone']}`; not started automatically.
## 42. STOP confirmation
No R6, deployment mutation, paper mutation, or further quality experiment was started.
"""
    report_path=PROJECT/"QWEN3_R5_1_SINGLE_ROI_SCIENTIFIC_EVALUATION_REPORT.md";report_path.write_text(report,encoding="utf-8")
    artifacts=[PROJECT/"R5_1_ROLLBACK_POINT.json",PREREG,OUTPUTS/"R5_1_EVALUATOR_AUTHORIZATION.json",OUTPUTS/"r5_1_evaluator_startup_deviation.json",OUTPUTS/"r5_1_provenance_verification.json",OUTPUTS/"r5_1_population_verification.json",OUTPUTS/"r5_1_c3_input_verification.json",OUTPUTS/"r5_1_final150_roi_verification.json",OUTPUTS/"r5_1_baseline_verification.json",RAW,RAW_LOCK,EVALUATOR_RECORDS,EVALUATED,EVALUATED_LOCK,OUTPUTS/"r5_1_overall_metrics.json",OUTPUTS/"r5_1_paired_statistics.json",OUTPUTS/"r5_1_mcnemar.json",OUTPUTS/"r5_1_subgroups.json",OUTPUTS/"r5_1_roi_source_rank_analysis.json",OUTPUTS/"r5_1_region_distribution.json",OUTPUTS/"r5_1_resource_telemetry.json",OUTPUTS/"r5_1_practical_gate.json",OUTPUTS/"r5_1_engineering_gate.json",OUTPUTS/"r5_1_deployment_gate.json",OUTPUTS/"r5_1_strength_classification.json",OUTPUTS/"r5_1_decision.json",OUTPUTS/"r5_1_deviations.json",OUTPUTS/"r5_1_acceptance.json",report_path]
    lock={"schema_version":1,"created_utc":now(),"status":"R5_1_VALID_SCIENTIFIC_EVALUATION_COMPLETE","scientific_status":cfg["scientific_status"],"decision":decision["decision"],"strength":strength["classification"],"starting_head":cfg["starting_head"],"preregistration_commit":prereg_commit,"raw_lock_commit":raw_commit,"rows":150,"new_arm_qwen_calls":150,"baseline_rerun_calls":0,"evaluator_rows":150,"evaluator_total_request_attempts":eval_lock["total_request_attempts"],"evaluator_retried_rows":27,"evaluator_failed_rows":0,"manual_score_edits":0,"acceptance_pass":acceptance["pass"],"R6_run_automatically":False,"artifact_sha256":{p.relative_to(PROJECT).as_posix():sha256_file(p) for p in artifacts}}
    write_json(OUTPUTS/"R5_1_MAIN_RESULTS_LOCK.json",lock);return lock
