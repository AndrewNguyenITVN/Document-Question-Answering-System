from pathlib import Path
from r3c.config import *
from r3c.io_utils import *

gate=read_json(ARM_B_GATE); cases=gate["cases"]
summary={"cases":len(cases),"reached_final_answer_marker":sum(x["reached_final_answer"] for x in cases),"missing_final_answer_marker":sum(not x["reached_final_answer"] for x in cases),"outputs_at_64_token_ceiling":sum(x["generation_tokens"]==64 for x in cases),"pathological_repetition":sum(x["pathological_repetition"] for x in cases),"affected_sample_ids":[x["sample_id"] for x in cases if x["generation_tokens"]==64]}
decision={"schema_version":1,"created_utc":now(),"decision":"SHOOTOUT_INCOMPLETE","reason":"Arm B technical-only 64-token format gate failed closed before final150 preregistration and scientific generation.","technical_gate_summary":summary,"arm_a_scientific_status":"NOT_RUN","arm_b_scientific_status":"NOT_RUN","evaluator_calls":0,"winner":None,"combined_system_runs":0,"deployment_changes":0}
write_json(OUTPUTS/"r3c_decision.json",decision)
write_json(OUTPUTS/"r3c_deviations.json",{"schema_version":1,"status":"NO_SCIENTIFIC_PROTOCOL_DEVIATION","items":[{"type":"PRE_SCIENTIFIC_ENGINEERING_EVENT","description":"The region embedding preparation process was interrupted once and resumed from per-crop hash checkpoints; total interrupted wall time was not captured, so only a lower bound is reported.","scientific_configuration_changed":False}],"prompt_changed_after_gate":False,"max_new_tokens_changed":False,"final150_scores_visible":False})
checks={"R1_R2_R3BA_provenance":"PASS","exact_frozen_C3":"PASS","page_retrieval_rerun":"NO","real_C3_pages_accounted":"PASS_329_UNIQUE","region_geometry":"PASS","region_cache_locked":"PASS","exactly_one_ROI_selected_per_query":"PASS","arm_b_technical_gate":"FAIL_CLOSED","preregistration":"NOT_CREATED_BY_DESIGN_AFTER_FAILED_GATE","final150_arm_a":"NOT_RUN","final150_arm_b":"NOT_RUN","raw_locks":"NOT_CREATED","evaluator":"NOT_RUN","statistics":"NOT_RUN","winner":"SHOOTOUT_INCOMPLETE","historical_projects_unchanged":"PASS","paper_untouched":"PASS","tests":"PASS","pip_check":"PASS"}
write_json(OUTPUTS/"r3c_acceptance.json",{"schema_version":1,"created_utc":now(),"status":"FAIL_CLOSED_BEFORE_FINAL150","checks":checks})
report=f'''# Qwen3 R3C minimal quality upgrade shootout — fail-closed status

## Scientific status

R3C stopped at the pre-scientific Arm B technical format gate. No final150 scientific generation, evaluator call, ACC/F1 analysis, winner selection, deployment, or combined ROI+prompt run occurred.

Candidate selection was informed by the post-failure R3B-A salvage analysis. R3C is a new preregistered comparative milestone and does not retroactively alter R3B-A. Because final150 has been repeatedly used in prior controlled studies, R3C is treated as exploratory design selection rather than independent confirmation.

## Completed preparation

- Frozen real-C3 provenance: PASS; retrieval and baseline Qwen were not rerun.
- Unique persisted C3 pages: 329.
- Deterministic 288-DPI tiles: 2,961 positions / 2,938 unique crop hashes.
- Exact-compatible R3A embedding reuse: 1,290 unique hashes.
- R3C-owned embedding cache: 1,648 unique hashes / 437,275,376 bytes.
- Exactly one ROI was selected for each of 150 queries, but no final150 Qwen generation used it.

## Fail-closed gate

The exact Arm B prompt SHA-256 was `{sha256_file(PROMPT_B)}`. On the deterministic 10-sample non-final150 technical population:

- 4 outputs hit the frozen 64-token ceiling;
- 2 never reached the `Final answer:` marker;
- 2 reached the marker but were blank or visibly incomplete at the ceiling;
- 0 showed pathological repetition.

The protocol requires fail-closed on any truncation and forbids increasing `max_new_tokens` or changing the prompt after this gate. Therefore R3C did not create `R3C_PREREGISTERED_CONFIG.json`, did not run either final150 arm, and did not call the evaluator.

## Decision

**SHOOTOUT_INCOMPLETE**

No R3C winner is claimed. No main scientific results lock or final scientific tag is created.

R3C is an exploratory internal design-selection study on the already exposed final150 population and is not presented as independent confirmation.

No R3C configuration was changed after final150 scientific scores became visible; no R3C scientific score became visible.

R3C did not combine ROI and evidence-focused prompting.

R1 remains the safe rollback: ColPali C3 + Qwen3-VL-8B NF4.
'''
REPORT.write_text(report,encoding="utf-8")
locked=[ROLLBACK,OUTPUTS/"r3c_provenance_verification.json",PAGE_MANIFEST,REGION_MANIFEST,CACHE_MANIFEST,SELECTED,ARM_B_GATE,OUTPUTS/"r3c_decision.json",OUTPUTS/"r3c_deviations.json",OUTPUTS/"r3c_acceptance.json",REPORT]
files={p.relative_to(WORKSPACE).as_posix():sha256_file(p) for p in locked}
write_json(OUTPUTS/"R3C_FAILURE_EVIDENCE_LOCK.json",{"schema_version":1,"created_utc":now(),"status":"FAIL_CLOSED_BEFORE_FINAL150","decision":"SHOOTOUT_INCOMPLETE","artifacts_sha256":files,"canonical_sha256":canonical_sha(files),"final150_generation_calls":0,"evaluator_calls":0,"scientific_scores_visible":False,"main_results_lock_created":False,"final_tag_created":False})
print(decision)
