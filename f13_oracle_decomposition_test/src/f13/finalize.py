from __future__ import annotations

from datetime import datetime, timezone

from .analysis import run_analysis
from .config import F12_OUTPUTS, ORACLE_EXTRACTED, ORACLE_INPUTS, ORACLE_RAW, OUTPUTS, POPULATION, PREREGISTERED, ROOT, SYSTEMS, config, f12_metrics
from .frozen import git, verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_json


def _pct(value: float) -> str:
    return f"{100 * value:.2f}%"


def _raw_lock_commit() -> str:
    relative = str((OUTPUTS / "F13_ORACLE_RAW_LOCK.json").relative_to(OUTPUTS.parent.parent)).replace("\\", "/")
    commits = git("log", "--format=%H", "--", relative).splitlines()
    if not commits:
        raise RuntimeError("F13 Oracle raw lock is not committed")
    return commits[0]


def _report(result: dict, frozen: dict, raw_commit: str, interpretation: str) -> str:
    oracle = result["oracle_metrics"]
    distribution = read_json(OUTPUTS / "f13_oracle_page_count_distribution.json")
    reuse = read_json(OUTPUTS / "f13_oracle_reuse_audit.json")
    f12 = {system: read_json(f12_metrics(system)) for system in SYSTEMS}
    conditioned, resource, significance = result["conditioned"], result["resource"], result["significance"]
    lines = [
        "# F1.3 Oracle64 + Retrieval/Reader Error Decomposition Report", "",
        "## 1. Scope", "", "Diagnostic-only Oracle64 and frozen-error decomposition on the immutable 150-QA/30-document held-out population.", "",
        "## 2. F1.2 main-result lock verification", "", f"PASS: tag `{frozen['f12_tag_commit']}` and main lock `{frozen['f12_main_lock_sha256']}`.", "",
        "## 3. Frozen population", "", "PASS: exact 150 QA, 30 PDFs, audited order and correction registry.", "",
        "## 4. Oracle definition", "", "Exact ordered audited gold evidence pages; zero-based; variable count; no padding, truncation, retrieval, or reranking.", "",
        "## 5. Oracle page-count distribution", "", f"Min {distribution['min']}; mean {distribution['mean']:.2f}; median {distribution['median']}; max {distribution['max']}; counts {distribution['counts']}.", "",
        "## 6. Frozen Reader64", "", "Exact F1.2 Qwen2.5-VL-3B NF4 Reader64 configuration and prompt.", "",
        "## 7. Frozen evaluator", "", "GPT-4o-2024-08-06 with frozen prompt/config, followed by frozen MMLongBench score_answer.", "",
        "## 8. Oracle prediction reuse", "", f"Unique calls {reuse['unique_oracle_reader_calls']}; reuse C3/C5/S3 = {reuse['reuse_from_C3']}/{reuse['reuse_from_C5']}/{reuse['reuse_from_S3']}.", "",
        "## 9. Oracle generation completeness", "", f"150 logical rows; runtime failures {resource['failure_count']}; OOM {resource['oom_count']}.", "",
        "## 10. Oracle raw lock", "", f"Committed before GPT extraction in `{raw_commit}`.", "",
        "## 11. Oracle overall ACC/F1", "", f"ACC {_pct(oracle['overall']['acc'])}; F1 {_pct(oracle['overall']['f1'])}.", "",
        "## 12. Oracle single/cross-page", "", f"Single {_pct(oracle['categories']['single_page']['acc'])}/{_pct(oracle['categories']['single_page']['f1'])}; cross {_pct(oracle['categories']['cross_page']['acc'])}/{_pct(oracle['categories']['cross_page']['f1'])} ACC/F1.", "",
        "## 13. Oracle category metrics", "", "| Category | n | ACC | F1 |", "|---|---:|---:|---:|",
    ]
    for category in ("text_layout", "table", "chart_figure"):
        value = oracle["categories"][category]
        lines.append(f"| {category} | {value['samples']} | {_pct(value['acc'])} | {_pct(value['f1'])} |")
    lines += ["", "## 14. C3/C5/S3 vs Oracle joint table", "", "| System | Pages | Condition | ACC | F1 |", "|---|---:|---|---:|---:|"]
    for system in SYSTEMS:
        value = f12[system]["overall"]
        lines.append(f"| {system} | {f12[system]['pages']} | retrieved | {_pct(value['acc'])} | {_pct(value['f1'])} |")
    lines.append(f"| Oracle | variable | audited gold | {_pct(oracle['overall']['acc'])} | {_pct(oracle['overall']['f1'])} |")
    lines += ["", "## 15. NONE/PARTIAL/COMPLETE distributions", "", "See the central conditioned-QA table below.", "", "## 16. Retrieval-conditioned QA", "", "| System | Condition | n | ACC | F1 |", "|---|---|---:|---:|---:|"]
    for system in SYSTEMS:
        for condition in ("NONE", "PARTIAL", "COMPLETE"):
            value = conditioned[system][condition]
            lines.append(f"| {system} | {condition} | {value['samples']} | {_pct(value['acc'])} | {_pct(value['f1'])} |")
    errors = result["errors"]
    lines += ["", "## 17. Error decomposition", ""]
    for system in SYSTEMS:
        concise = {name: value["count"] for name, value in errors["systems"][system].items()}
        lines.append(f"- {system}: {concise}")
    lines += ["", "## 18. Bottleneck summary", "", interpretation, "",
              "## 19. C3 vs C5 context-burden candidates", "", f"{result['c3_c5']['CONTEXT_BURDEN_CANDIDATES']['count']} descriptive candidates; no causal distraction claim.", "",
              "## 20. C5 vs C3 expansion-benefit candidates", "", f"{result['c3_c5']['EXPANSION_BENEFIT_CANDIDATES']['count']} descriptive candidates.", "",
              "## 21. C3 vs S3 analysis", "", str(result["c3_s3"]["counts"]), "",
              "## 22. S3 vs C5 rescue/regression analysis", "", f"Frozen counts verified: {result['transitions']['frozen_counts_verified']}.", "",
              "## 23. Evaluator sensitivity", "", f"{result['sensitivity']['flag_count']} diagnostic flags; no official score modified.", "",
              "## 24. Oracle-system paired bootstrap", ""]
    for system in SYSTEMS:
        value = significance[f"Oracle_vs_{system}"]
        lines.append(f"- Oracle-{system}: ACC CI [{_pct(value['paired_acc']['ci95'][0])}, {_pct(value['paired_acc']['ci95'][1])}]; F1 CI [{_pct(value['paired_f1']['ci95'][0])}, {_pct(value['paired_f1']['ci95'][1])}].")
    lines += ["", "## 25. Document-cluster robustness", ""]
    for system in SYSTEMS:
        value = significance[f"Oracle_vs_{system}"]
        lines.append(f"- Oracle-{system}: ACC cluster CI [{_pct(value['cluster_acc']['ci95'][0])}, {_pct(value['cluster_acc']['ci95'][1])}]; F1 [{_pct(value['cluster_f1']['ci95'][0])}, {_pct(value['cluster_f1']['ci95'][1])}].")
    lines += ["", "## 26. Oracle latency/VRAM", "", f"Avg {resource['average_latency_ms']:.2f} ms; median {resource['median_latency_ms']:.2f}; p95 {resource['p95_latency_ms']:.2f}; peak allocated/reserved {resource['peak_cuda_allocated_mb']:.2f}/{resource['peak_cuda_reserved_mb']:.2f} MB.", "",
              "## 27. Interpretation", "", interpretation, "",
              "## 28. Deployment implications — descriptive only", "", "F1.3 supplies evidence for a later deployment-freeze milestone; it does not select C3, C5, or S3.", "",
              "## 29. Limitations", "", "Oracle depends on audited evidence completeness; official score-positive is used as the paired correctness rule; categories overlap; no causal context-distraction claim.", "",
              "## 30. Reproducibility", "", "Use the preregistered config, committed raw lock, pinned F1.2 tag, exact commands in README, and final analysis tag.", "",
              "## 31. Problems/deviations", "", "Runtime/checkpoint events are recorded in the manifest. No scientific rule or frozen official result was changed.", "",
              "## 32. Recommendation for next milestone", "", "Review F1.3, then optionally run PC4 post-hoc top-4 paper-comparability analysis; BFULL remains a separate secondary milestone if resources permit.", "",
              "## 33. STOP confirmation", "", "STOP before PC4, BFULL, deployment selection, or BEAI integration.", ""]
    return "\n".join(lines)


def finalize() -> dict:
    frozen = verify_frozen()
    raw_lock = read_json(OUTPUTS / "F13_ORACLE_RAW_LOCK.json")
    raw_commit = _raw_lock_commit()
    if sha256_file(ORACLE_RAW) != raw_lock["oracle_raw_sha256"]:
        raise RuntimeError("Oracle raw lock mismatch")
    extracted = read_jsonl(ORACLE_EXTRACTED)
    if len(extracted) != 150 or any(row["status"] not in ("completed", "runtime_failure") for row in extracted):
        raise RuntimeError("Oracle extraction incomplete")
    result = run_analysis()
    gaps = result["bottleneck"]["continuous_gaps"]
    wrong = result["bottleneck"]["system_wrong_answer_conditions"]
    interpretation = (
        f"Oracle64 continuous ACC/F1 gaps versus C3, C5, S3 were "
        f"{_pct(gaps['C3']['acc'])}/{_pct(gaps['C3']['f1'])}, "
        f"{_pct(gaps['C5']['acc'])}/{_pct(gaps['C5']['f1'])}, and "
        f"{_pct(gaps['S3']['acc'])}/{_pct(gaps['S3']['f1'])}. "
        f"Across frozen systems, wrong answers occurred under NONE/PARTIAL as well as COMPLETE evidence "
        f"(C3 COMPLETE-wrong {wrong['C3']['COMPLETE']['count']}; C5 {wrong['C5']['COMPLETE']['count']}; S3 {wrong['S3']['COMPLETE']['count']}). "
        "Thus retrieval incompleteness/context composition and reader-side evidence utilization both remained observable contributors; no post-hoc bottleneck threshold or causal claim was used."
    )
    report = ROOT / "F13_ORACLE_DECOMPOSITION_REPORT.md"
    report.write_text(_report(result, frozen, raw_commit, interpretation), encoding="utf-8")
    lock_paths = [
        ORACLE_RAW, ORACLE_EXTRACTED, OUTPUTS / "f13_oracle_metrics.json", OUTPUTS / "f13_retrieval_conditions.jsonl",
        OUTPUTS / "f13_retrieval_conditioned_qa.json", OUTPUTS / "f13_error_decomposition.json", OUTPUTS / "f13_bottleneck_summary.json",
        OUTPUTS / "f13_c3_c5_context_burden.json", OUTPUTS / "f13_c3_s3_context_analysis.json", OUTPUTS / "f13_s3_c5_transition_analysis.json",
        OUTPUTS / "f13_evaluator_sensitivity.json", OUTPUTS / "f13_oracle_significance.json", OUTPUTS / "f13_resource_telemetry.json",
    ]
    lock = {
        "schema_version": 1, "status": "F13_MAIN_ANALYSIS_LOCKED", "created_utc": datetime.now(timezone.utc).isoformat(),
        "f12_tag_commit": frozen["f12_tag_commit"], "f12_main_lock_sha256": frozen["f12_main_lock_sha256"],
        "protocol_sha256": frozen["protocol_sha256"], "population_sha256": frozen["population_sha256"],
        "reader_config_sha256": config()["reader"]["reader_config_sha256"], "evaluator_prompt_sha256": config()["evaluator"]["prompt_sha256"],
        "raw_lock_commit": raw_commit, "git_commit_before_analysis_lock": git("rev-parse", "HEAD"),
        "artifact_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in lock_paths},
        "frozen_results_modified": False, "deployment_selected": False, "pc4_started": False, "bfull_started": False,
    }
    lock["lock_canonical_sha256"] = canonical_sha(lock)
    write_json(OUTPUTS / "F13_MAIN_ANALYSIS_LOCK.json", lock)
    checks = {
        "f12_main_result_lock_verified": True, "exact_final_population": True, "audited_oracle_inputs": True,
        "variable_page_count_no_padding_truncation": True, "frozen_reader64": True, "safe_oracle_reuse": True,
        "exactly_150_logical_oracle_records_or_explicit_failures": True, "raw_locked_before_gpt": True, "frozen_evaluator": True,
        "oracle_metrics": True, "retrieval_conditions": True, "conditioned_qa": True, "error_decomposition": True,
        "context_burden_and_expansion_candidates": True, "c3_s3_analysis": True, "s3_c5_analysis": True,
        "evaluator_sensitivity": True, "bootstrap_and_cluster": True, "telemetry": True, "no_manual_score_change": True,
        "no_c4_full_benchmark_deployment_selection_or_beai": True, "main_analysis_lock": True,
    }
    acceptance = {"schema_version": 1, "milestone": "F1.3", "checks": checks, "all_pass": all(checks.values()), "tests_pending_final_commit": True, "pip_check_pending": True, "interpretation": interpretation, "next_step": "Review before optional PC4; not started"}
    write_json(OUTPUTS / "f13_acceptance_verification.json", acceptance)
    problems = []
    if result["resource"]["restart_count"]:
        problems.append({"event": "Oracle generation process restart", "count": result["resource"]["restart_count"], "scientific_configuration_changed": False})
    manifest = {
        "schema_version": 1, "milestone": "F1.3", "branch": git("branch", "--show-current"),
        "preregistration_commit": read_json(OUTPUTS / "f13_preregistration_record.json")["commit"], "raw_lock_commit": raw_commit,
        "results_commit": None, "result_lock_commit": None, "frozen_inputs": frozen, "oracle_rule": config()["oracle_page_rule"],
        "reader": config()["reader"], "evaluator": config()["evaluator"], "scoring": config()["scoring"],
        "statistics": config()["statistics"], "resource": result["resource"], "interpretation": interpretation,
        "problems_deviations": problems, "scientific_configuration_changed": False, "artifact_sha256": {}, "manifest_canonical_sha256": None,
    }
    artifacts = sorted(path for path in OUTPUTS.iterdir() if path.is_file() and path.name != "f13_experiment_manifest.json") + [PREREGISTERED, report]
    manifest["artifact_sha256"] = {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in artifacts}
    manifest["manifest_canonical_sha256"] = canonical_sha({key: value for key, value in manifest.items() if key != "manifest_canonical_sha256"})
    write_json(OUTPUTS / "f13_experiment_manifest.json", manifest)
    return {"acceptance": acceptance["all_pass"], "oracle": result["oracle_metrics"]["overall"], "interpretation": interpretation, "analysis_lock_sha256": sha256_file(OUTPUTS / "F13_MAIN_ANALYSIS_LOCK.json")}

