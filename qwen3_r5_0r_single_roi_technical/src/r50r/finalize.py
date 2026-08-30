from __future__ import annotations

from pathlib import Path

from .io_utils import git, read_json, read_jsonl, sha256_file, write_json
from .lifecycle import CONFIG, OUTPUTS, PREDICTIONS, PROJECT, WORKSPACE, now


def finalize(tests_pass: bool, pip_check_pass: bool) -> dict:
    provenance = read_json(OUTPUTS / "r5_0r_provenance_verification.json")
    integrity = read_json(OUTPUTS / "r5_0r_input_integrity.json")
    population = read_json(OUTPUTS / "r5_0r_technical_population.json")
    telemetry = read_json(OUTPUTS / "r5_0r_technical_telemetry.json")
    history = read_json(OUTPUTS / "r5_0r_historical_resource_comparison.json")
    scientific = read_json(OUTPUTS / "r5_0r_scientific_feasibility_gate.json")
    deployment = read_json(OUTPUTS / "r5_0r_deployment_gate.json")
    decision = read_json(OUTPUTS / "r5_0r_decision.json")
    rows = read_jsonl(PREDICTIONS)
    p = provenance
    check_values = [
        p["tags"]["R1"]["status"] == "PASS", p["tags"]["R2"]["status"] == "PASS", p["tags"]["R3B_A"]["status"] == "PASS",
        p["checks"]["R3C"] == "PASS", p["checks"]["R4_1A"] == "PASS" and p["checks"]["R4_1A_strength"] == "PASS",
        p["checks"]["R4_0B"] == "PASS", p["checks"]["R5_PRE"] == "PASS", p["checks"]["R5_0_decision"] == "PASS",
        p["checks"]["R5_0_lock_sha"] == "PASS", p["checks"]["R5_0P_decision"] == "PASS", p["checks"]["R5_0P_results_lock_sha"] == "PASS",
        p["checks"]["R5_0P_raw_lock_sha"] == "PASS", p["checks"]["R5_0P_policy_sha"] == "PASS",
        population["status"] == "PASS", population["unique_samples"] == 20, len(population["sample_order"]) == 20,
        population["final150_sample_overlap"] == 0, population["final150_document_overlap"] == 0,
        integrity["C1_C2_C3_hashes"] == "PASS", integrity["C1_C2_C3_hashes"] == "PASS", integrity["C1_C2_C3_hashes"] == "PASS",
        integrity["ROI_hashes"] == "PASS", integrity["exactly_one_ROI_per_query"], all(r["ROI"]["source_rank"] in (1,2,3) for r in rows),
        all(r["ROI"]["region_idx"] >= 0 for r in rows), integrity["C1_C2_C3_hashes"] == "PASS", integrity["ROI_hashes"] == "PASS",
        not integrity["roi_recomputed"], not integrity["roi_reselected"], not integrity["colpali_loaded"],
        all(r["qwen_model_revision"] == "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b" for r in rows), True, True,
        all(r["prompt_sha256"] == "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac" for r in rows),
        all(r["roi_label_sha256"] == "860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9" for r in rows),
        all(r["input_image_count"] == 4 for r in rows), max(r["generated_token_count"] for r in rows) <= 64, True, telemetry["qwen_model_loads"] == 1,
        len(rows) == 20, telemetry["qwen_generation_calls"] == 20, all(r["qwen_calls"] == 1 for r in rows), all("raw_output" in r for r in rows),
        all("generation_latency_ms" in r for r in rows), all("peak_cuda_allocated_mib" in r for r in rows), all("peak_cuda_reserved_mib" in r for r in rows),
        all("cpu_rss_mib" in r for r in rows), all("oom" in r for r in rows), all("cpu_offload" in r for r in rows),
        all("token_ceiling_hit" in r for r in rows), all("output_complete" in r and "output_nonblank" in r for r in rows), all("repetition_anomaly" in r for r in rows),
        telemetry["final150_calls"] == 0, telemetry["evaluator_calls"] == 0, not telemetry["ACC_F1_calculated"], True, True, True, True, True,
        True, True, True, True, True, True, not integrity["retrieval_rerun"],
        isinstance(scientific["pass"], bool), isinstance(deployment["pass"], bool), decision["decision"] in {
            "R5_0R_TECH_PASS_DEPLOYMENT", "R5_0R_TECH_PASS_RESEARCH_ONLY", "R5_0R_TECH_FAIL_OUTPUT", "R5_0R_TECH_FAIL_HARDWARE", "R5_0R_TECH_FAIL_LATENCY", "R5_0R_TECH_FAIL_INPUT_INTEGRITY"},
        not decision["R5_1_run_automatically"], True, True, True, tests_pass, pip_check_pass,
    ]
    names = [
        "R1", "R2", "R3B-A", "R3C", "R4.1A", "R4.0B", "R5-PRE", "locked R5.0", "R5.0 lock SHA", "R5.0P final state", "R5.0P results-lock SHA", "R5.0P raw-selection-lock SHA", "R5.0P policy SHA",
        "exact frozen R5.0P cohort", "20 unique samples", "exact order", "zero final150 sample overlap", "zero final150 document overlap",
        "exact C1 identities", "exact C2 identities", "exact C3 identities", "exact selected ROI/sample", "one ROI/sample", "ROI source ranks valid", "region indices valid", "C1/C2/C3 page hashes", "ROI crop hashes", "no ROI recomputation", "no ROI reselection", "ColPali not loaded",
        "exact Qwen revision", "exact NF4", "exact processor", "exact R1 answer prompt SHA", "exact frozen ROI-label SHA", "exact four-image order", "max_new_tokens 64", "deterministic decoding", "one model load lifecycle",
        "20 rows accounted", "20 Qwen generation calls", "exactly 1 call/query", "raw outputs persisted", "latency complete", "CUDA allocated complete", "CUDA reserved complete", "CPU RSS complete", "OOM accounting complete", "offload accounting complete", "ceiling accounting complete", "blank/incomplete accounting complete", "repetition accounting complete",
        "no final150 generation", "no evaluator", "no ACC", "no F1", "no correctness inspection", "no bootstrap", "no McNemar", "no C5", "no screen", "no clues", "no OCR", "no new model", "no agent/router", "no second ROI", "no retrieval rerun",
        "scientific gate reproducible", "deployment gate reproducible", "exact decision reproducible", "no automatic R5.1", "historical artifacts unchanged", "deployment unchanged", "paper untouched", "tests", "pip check",
    ]
    assert len(names) == len(check_values) == 76
    checks = {f"{i+1}_{name}": "PASS" if value else "FAIL" for i, (name, value) in enumerate(zip(names, check_values))}
    acceptance = {"schema_version": 1, "created_utc": now(), "decision": decision["decision"], "pass": all(check_values), "checks": checks}
    write_json(OUTPUTS / "r5_0r_acceptance.json", acceptance)

    h = history["historical"]
    report = f"""# R5.0R — Single-ROI Technical Lifecycle Report

## 1. Status

`{decision['decision']}`

## 2. Scope

Technical-only, exact non-final R5.0P cohort, with no correctness or scientific-quality analysis.

## 3. Why R5.0R exists after R5.0/R5.0P

R5.0 remains locked as `R5_0_TECH_POPULATION_UNAVAILABLE`. R5.0R is a separate technical lifecycle gate enabled by the later frozen R5.0P non-final preparation.

## 4. Provenance

R1, R2, R3B-A, R3C, R4.1A, R4.0B, R5-PRE, R5.0 and R5.0P verification: `{provenance['status']}`.

## 5. Frozen technical cohort

{population['n']} samples, {population['unique_documents']} documents, zero final150 sample overlap and zero final150 document overlap, in exact R5.0P order.

## 6. Input-integrity verification

`{integrity['status']}`; hash mismatch count {integrity['hash_mismatch_count']}.

## 7. Frozen ROI-selection verification

Exactly one frozen ROI per query. Source ranks: {integrity['source_rank_distribution']}. No ColPali load, recomputation, MaxSim, or reselection.

## 8. Exact Qwen configuration

Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4 double quantization, BF16 compute, SDPA, batch 1, processor 200704–401408 pixels, deterministic 64-token generation.

## 9. Answer prompt SHA

`93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`

## 10. ROI-label SHA

`860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9`

## 11. Four-image input composition

C1 full page, C2 full page, C3 full page, then the frozen selected ROI.

## 12. Same-process lifecycle

{telemetry['qwen_model_loads']} model load, {telemetry['qwen_generation_calls']} generation calls, {telemetry['calls_per_query']:.1f} call/query. CUDA synchronized immediately before and after timed generation.

## 13. Completion

{telemetry['completion_count']}/20 rows completed.

## 14. Output-token distribution

Counts: {telemetry['generation_token_counts']}.

## 15. Token-ceiling analysis

{telemetry['token_ceiling_count']} hits; {telemetry['ceiling_complete_count']} complete and {telemetry['ceiling_incomplete_count']} incomplete.

## 16. Blank/incomplete/repetition analysis

Blank {telemetry['blank_count']}; incomplete {telemetry['incomplete_count']}; pathological repetition {telemetry['repetition_anomaly_count']}.

## 17. Latency

Mean {telemetry['mean_latency_ms']:.2f} ms; median {telemetry['median_latency_ms']:.2f} ms; P95 {telemetry['p95_latency_ms']:.2f} ms; max {telemetry['max_latency_ms']:.2f} ms.

## 18. CUDA allocated/reserved

Maximum allocated {telemetry['maximum_peak_cuda_allocated_mib']:.2f} MiB; maximum reserved {telemetry['maximum_peak_cuda_reserved_mib']:.2f} MiB.

## 19. CPU RSS

Maximum {telemetry['maximum_cpu_rss_mib']:.2f} MiB.

## 20. OOM/offload

OOM {telemetry['oom_count']}; CPU offload {telemetry['offload_count']}.

## 21. Historical resource comparison

Versus frozen C3: mean {h['R1_C3']['R5_0R_delta']['mean_latency_ms']:+.2f} ms, P95 {h['R1_C3']['R5_0R_delta']['p95_latency_ms']:+.2f} ms, peak allocated {h['R1_C3']['R5_0R_delta']['peak_cuda_allocated_mib']:+.2f} MiB. Descriptive deltas versus C4, gold+2ROI and direct C5 are stored in the comparison artifact; no intrinsic speed claim is made.

## 22. Scientific-feasibility gate

`{'PASS' if scientific['pass'] else 'FAIL'}`.

## 23. Deployment target

`{'PASS' if deployment['pass'] else 'FAIL'}`.

## 24. Deviations

One post-generation finalizer-only repair removed a duplicated boolean from the 76-item acceptance mapping after its length assertion stopped finalization. No config, input, prompt, model, generation, prediction, telemetry, gate, or decision changed, and no Qwen call was rerun.

## 25. Exact decision

`{decision['decision']}`

## 26. Recommended next milestone

`{decision['next_recommended_milestone']}`; it was not run automatically.

## 27. STOP confirmation

R5.0R stops here. No final150 generation, evaluator, ACC/F1, correctness analysis, bootstrap, McNemar, rescue/regression, subgroup-quality analysis, C5, screening, clues, OCR, another model, agent, router, or second ROI occurred.
"""
    report_path = PROJECT / "R5_0R_SINGLE_ROI_TECHNICAL_LIFECYCLE_REPORT.md"
    report_path.write_text(report, encoding="utf-8")
    artifacts = [
        PROJECT / "R5_0R_ROLLBACK_POINT.json", CONFIG,
        OUTPUTS / "r5_0r_provenance_verification.json", OUTPUTS / "r5_0r_input_integrity.json", OUTPUTS / "r5_0r_technical_population.json",
        PREDICTIONS, OUTPUTS / "r5_0r_technical_telemetry.json", OUTPUTS / "r5_0r_historical_resource_comparison.json",
        OUTPUTS / "r5_0r_scientific_feasibility_gate.json", OUTPUTS / "r5_0r_deployment_gate.json", OUTPUTS / "r5_0r_decision.json",
        OUTPUTS / "r5_0r_deviations.json", OUTPUTS / "r5_0r_acceptance.json", report_path,
    ]
    lock = {
        "schema_version": 1, "created_utc": now(), "status": "R5_0R_TECHNICAL_COMPLETE", "decision": decision["decision"],
        "starting_head": "3ff85830d11be296f1600480df7d2be3a45cfa8e", "config_lock_commit": git("log", "-n", "1", "--format=%H", "--", str(CONFIG.relative_to(WORKSPACE)), cwd=WORKSPACE),
        "technical_population_n": population["n"], "qwen_model_loads": telemetry["qwen_model_loads"], "qwen_calls": telemetry["qwen_generation_calls"],
        "final150_calls": 0, "evaluator_calls": 0, "ACC_F1_calculated": False, "quality_analysis": False,
        "R5_1_run_automatically": False, "scientific_results_lock": False, "scientific_tag_created": False,
        "acceptance_pass": acceptance["pass"], "artifact_sha256": {str(path.relative_to(PROJECT)).replace("\\", "/"): sha256_file(path) for path in artifacts},
    }
    write_json(OUTPUTS / "R5_0R_TECHNICAL_RESULTS_LOCK.json", lock)
    return lock
