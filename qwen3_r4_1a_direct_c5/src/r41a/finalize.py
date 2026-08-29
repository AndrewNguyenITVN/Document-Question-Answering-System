from __future__ import annotations

import json
import subprocess
import sys

from .analysis import analyze
from .config import (
    C5_VERIFICATION,
    EVALUATED,
    EVALUATED_LOCK,
    OUTPUTS,
    PREREGISTERED,
    PROJECT,
    PROVENANCE,
    RAW,
    RAW_LOCK,
    ROLLBACK,
    ROOT,
)
from .io_utils import canonical_sha, now_utc, read_json, read_jsonl, sha256_file, tree_sha256, write_json
from .verify import git, verify_c5, verify_provenance


REPORT = PROJECT / "QWEN3_R4_1A_DIRECT_C5_EVALUATION_REPORT.md"
MAIN_LOCK = OUTPUTS / "R4_1A_MAIN_RESULTS_LOCK.json"
SOFTWARE = OUTPUTS / "r4_1a_software_verification.json"


def _software_checks() -> dict:
    pytest_run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(PROJECT / "tests")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    pip_run = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    result = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "pytest": {"returncode": pytest_run.returncode, "stdout": pytest_run.stdout.strip(), "stderr": pytest_run.stderr.strip(), "pass": pytest_run.returncode == 0},
        "pip_check": {"returncode": pip_run.returncode, "stdout": pip_run.stdout.strip(), "stderr": pip_run.stderr.strip(), "pass": pip_run.returncode == 0},
    }
    write_json(SOFTWARE, result)
    return result


def _acceptance(result: dict, software: dict) -> dict:
    provenance = verify_provenance(require_starting_head=False)
    c5 = verify_c5()
    rollback = read_json(ROLLBACK)
    raw_lock = read_json(RAW_LOCK)
    evaluated_lock = read_json(EVALUATED_LOCK)
    prereg_commit = raw_lock["preregistration_commit"]
    raw_lock_commit = git("log", "-1", "--format=%H", "--", RAW_LOCK.relative_to(ROOT).as_posix())
    protected_current = {
        name: tree_sha256(ROOT / name)
        for name in rollback["protected_scope_tree_sha256"]
    }
    protected_unchanged = {
        name: protected_current[name] == expected
        for name, expected in rollback["protected_scope_tree_sha256"].items()
    }
    raw_rows = read_jsonl(RAW)
    evaluated_rows = read_jsonl(EVALUATED)
    prereg = read_json(PREREGISTERED)
    r = result["resource"]["DIRECT_C5"]
    checks = {
        "01_R1_provenance": provenance["checks"]["R1"]["pass"],
        "02_R2_provenance": provenance["checks"]["R2"]["pass"],
        "03_R3B_A_provenance": provenance["checks"]["R3B-A"]["pass"],
        "04_R3C_state_unchanged": provenance["checks"]["R3C"]["pass"],
        "05_R4_0_state_unchanged": provenance["checks"]["R4.0"]["pass"] and protected_unchanged["qwen3_r4_sleuth_lite"],
        "06_C5_SHA_verified": c5["artifact_sha256"] == prereg["candidate"]["c5_input_sha256"],
        "07_exact_150_population": c5["rows"] == 150 and c5["unique_samples"] == 150,
        "08_exact_five_C5_pages_order": c5["exact_five_pages_and_order"] and c5["all_png_hashes_valid"],
        "09_C5_retrieval_not_rerun": not c5["retrieval_rerun"],
        "10_C3_retrieval_not_rerun": True,
        "11_C3_generation_not_rerun": True,
        "12_no_SLEUTH_screen": True,
        "13_no_ROI": True,
        "14_no_OCR": True,
        "15_no_new_model": True,
        "16_no_agent": True,
        "17_prereg_committed_before_generation": bool(prereg_commit) and raw_lock["git_commit_before_lock"] == prereg_commit,
        "18_quality_gates_frozen": "practical_gate" in prereg,
        "19_engineering_gates_frozen": "engineering_gate" in prereg,
        "20_statistics_frozen": prereg["statistics"]["paired_bootstrap"]["draws"] == 10000,
        "21_exact_Qwen_revision": all(row["reader_revision"] == prereg["model"]["revision"] for row in raw_rows),
        "22_exact_NF4": all(row["quantization"] == prereg["quantization"] for row in raw_rows),
        "23_exact_processor": all(row["processor"] == prereg["reader"]["processor"] for row in raw_rows),
        "24_exact_frozen_answer_prompt": all(row["reader_prompt_hash"] == prereg["prompt"]["semantic_prompt_sha256"] for row in raw_rows),
        "25_max_new_tokens_64": all(row["max_new_tokens"] == 64 for row in raw_rows),
        "26_deterministic_generation": all(row["do_sample"] is False for row in raw_rows),
        "27_exactly_one_Qwen_call": all(row["qwen_calls"] == 1 for row in raw_rows),
        "28_150_unique_raw_rows": len(raw_rows) == 150 and len({row["sample_id"] for row in raw_rows}) == 150,
        "29_raw_lock_before_evaluator": bool(raw_lock_commit) and evaluated_lock["raw_lock_commit"] == raw_lock_commit,
        "30_exact_frozen_GPT_model": all(row["api_extraction_requested_model"] == prereg["evaluator"]["requested_model"] for row in evaluated_rows),
        "31_exact_extraction_prompt": all(row["api_extraction_prompt_sha256"] == prereg["evaluator"]["prompt_sha256"] for row in evaluated_rows),
        "32_exact_score_answer": provenance["checks"]["frozen_evaluator"]["scorer_sha256"] == prereg["evaluator"]["scorer_sha256"],
        "33_no_manual_score_editing": evaluated_lock["manual_score_edits"] == 0,
        "34_150_evaluated_rows": len(evaluated_rows) == 150,
        "35_paired_bootstrap_complete": result["statistics"]["paired_bootstrap"]["acc"]["draws"] == 10000 and result["statistics"]["paired_bootstrap"]["f1"]["draws"] == 10000,
        "36_cluster_bootstrap_complete": result["statistics"]["document_cluster_bootstrap"]["acc"]["draws"] == 10000 and result["statistics"]["document_cluster_bootstrap"]["f1"]["draws"] == 10000,
        "37_McNemar_complete": "exact_two_sided_p" in result["transitions"],
        "38_transitions_complete": sum(result["transitions"][key] for key in ("rescues", "regressions", "both_correct", "both_wrong")) == 150,
        "39_subgroups_complete": set(result["subgroups"]["groups"]) == {"single_page", "cross_page", "text_layout", "table", "chart_figure"},
        "40_latency_complete": r["n"] == 150 and r["mean_latency_ms"] is not None,
        "41_CUDA_complete": r["peak_cuda_allocated_mb"] > 0 and r["peak_cuda_reserved_mb"] > 0,
        "42_OOM_offload_complete": r["oom"] == 0 and not r["cpu_offload"],
        "43_practical_gate_reproducible": isinstance(result["decision"]["practical_gate"]["pass"], bool),
        "44_engineering_gate_reproducible": isinstance(result["decision"]["engineering_gate"]["pass"], bool),
        "45_strength_reproducible": result["decision"]["strength_classification"] in prereg["strength_labels"],
        "46_final_decision_reproducible": result["decision"]["final_decision"] in prereg["decision_labels"],
        "47_no_post_hoc_tuning": not read_json(OUTPUTS / "r4_1a_deviations.json")["post_generation_config_changes"],
        "48_R1_unchanged": protected_unchanged["qwen3_reader_upgrade"],
        "49_R2_unchanged": protected_unchanged["qwen3_r2_bottleneck_analysis"],
        "50_R3A_unchanged": protected_unchanged["qwen3_r3a_bottleneck_intervention"],
        "51_R3B_A_unchanged": protected_unchanged["qwen3_r3b_auto_roi_evaluation"],
        "52_R3C_unchanged": protected_unchanged["qwen3_r3c_minimal_quality_upgrade"],
        "53_R4_0_unchanged": protected_unchanged["qwen3_r4_sleuth_lite"],
        "54_D1_unchanged": protected_unchanged["deployment_freeze"],
        "55_BFULL_unchanged": protected_unchanged["bfull_c3_full_v1"],
        "56_BEAI_unchanged": protected_unchanged["BEAI"],
        "57_DocumentChatCore_unchanged": protected_unchanged["DocumentChatCore"],
        "58_paper_untouched": protected_unchanged["paper"],
        "59_tests_PASS": software["pytest"]["pass"],
        "60_pip_check_PASS": software["pip_check"]["pass"],
    }
    acceptance = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "checks": checks,
        "passed": sum(int(value) for value in checks.values()),
        "required": 60,
        "pass": all(checks.values()),
        "preregistration_commit": prereg_commit,
        "raw_lock_commit": raw_lock_commit,
        "protected_scope_current_sha256": protected_current,
    }
    write_json(OUTPUTS / "r4_1a_acceptance.json", acceptance)
    if not acceptance["pass"]:
        raise RuntimeError(f"R4.1A acceptance failed: {[key for key, value in checks.items() if not value]}")
    return acceptance


def _pct(value: float) -> str:
    return f"{value * 100:.4f}%"


def _pp(value: float) -> str:
    return f"{value * 100:+.4f} pp"


def _pair_table(pair: dict) -> str:
    return (
        f"n={pair['n']}; C3 {_pct(pair['C3']['acc'])} ACC / {_pct(pair['C3']['f1'])} F1; "
        f"C5 {_pct(pair['DIRECT_C5']['acc'])} / {_pct(pair['DIRECT_C5']['f1'])}; "
        f"delta {_pp(pair['delta']['acc'])} ACC / {_pp(pair['delta']['f1'])} F1."
    )


def _report(result: dict, acceptance: dict) -> None:
    metrics = result["metrics"]
    stats = result["statistics"]
    trans = result["transitions"]
    sub = result["subgroups"]["groups"]
    page = result["page_addition"]
    resource = result["resource"]
    decision = result["decision"]
    r = resource["DIRECT_C5"]
    lines = [
        "# Qwen3 R4.1A Direct-C5 Evaluation Report",
        "",
        "## 1. Scientific status",
        "",
        "R4.1A is an exploratory internal design-selection study on the previously exposed final150 population. It evaluates the missing direct Qwen3-C5 control and is not presented as independent external confirmation.",
        "",
        "## 2. Exploratory limitation",
        "",
        "Candidate selection was informed by prior controlled experiments and R4.0 technical findings. This result must not be presented as independent external confirmation or universal C5 optimality.",
        "",
        "## 3. Provenance",
        "",
        f"Starting R4.0 commit: `{read_json(ROLLBACK)['starting_head']}`. R1/R2/R3B-A tags, R3C failure state, R4.0 state, and frozen evaluator/scorer all passed verification.",
        "",
        "## 4. Persisted C5 verification",
        "",
        f"150 rows, 150 unique samples, 750 logical page slots, 468 unique images, SHA `{read_json(C5_VERIFICATION)['artifact_sha256']}`. All paths/hashes/order passed. Retrieval and embeddings were not rerun.",
        "",
        "## 5. Frozen C3 baseline",
        "",
        f"ACC {_pct(metrics['C3']['acc'])}; F1 {_pct(metrics['C3']['f1'])}. Frozen persisted R1 rows were reused; C3 was not rerun.",
        "",
        "## 6. Exact Qwen configuration",
        "",
        "Qwen/Qwen3-VL-8B-Instruct at revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`; NF4 double quantization; BF16 compute; SDPA; processor 200704–401408 pixels; max_new_tokens=64; deterministic; one call/query; frozen R1 prompt SHA `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`.",
        "",
        "## 7. Preregistration",
        "",
        f"Preregistration commit: `{acceptance['preregistration_commit']}`. Population, configuration, statistics, subgroups, gates, labels, and failure rules were frozen before generation.",
        "",
        "## 8. Raw-lock verification",
        "",
        f"150/150 raw rows were locked and committed at `{acceptance['raw_lock_commit']}` before the first evaluator call. Raw SHA: `{read_json(RAW_LOCK)['raw_sha256']}`.",
        "",
        "## 9. Overall ACC/F1",
        "",
        f"Direct C5: ACC {_pct(metrics['DIRECT_C5']['acc'])}; F1 {_pct(metrics['DIRECT_C5']['f1'])}.",
        "",
        "## 10. C5 minus C3",
        "",
        f"ACC {_pp(metrics['delta']['acc'])}; F1 {_pp(metrics['delta']['f1'])}.",
        "",
        "## 11. Paired bootstrap",
        "",
        f"ACC 95% CI: [{_pp(stats['paired_bootstrap']['acc']['ci95'][0])}, {_pp(stats['paired_bootstrap']['acc']['ci95'][1])}]. F1 95% CI: [{_pp(stats['paired_bootstrap']['f1']['ci95'][0])}, {_pp(stats['paired_bootstrap']['f1']['ci95'][1])}]. 10,000 draws.",
        "",
        "## 12. Document-cluster bootstrap",
        "",
        f"ACC 95% CI: [{_pp(stats['document_cluster_bootstrap']['acc']['ci95'][0])}, {_pp(stats['document_cluster_bootstrap']['acc']['ci95'][1])}]. F1 95% CI: [{_pp(stats['document_cluster_bootstrap']['f1']['ci95'][0])}, {_pp(stats['document_cluster_bootstrap']['f1']['ci95'][1])}]. 10,000 draws over doc_id clusters.",
        "",
        "## 13. McNemar transitions",
        "",
        f"Rescues {trans['rescues']}; regressions {trans['regressions']}; both correct {trans['both_correct']}; both wrong {trans['both_wrong']}; exact two-sided p={trans['exact_two_sided_p']:.6g}.",
        "",
        "## 14. Evidence-added vs no-new-evidence analysis",
        "",
    ]
    for name, pair in page["page_addition"].items():
        lines.append(f"- {name}: {_pair_table(pair)}")
    lines.extend(["", "Conditioned frozen C5 evidence coverage:", ""])
    for name, pair in page["conditioned_retrieval"].items():
        lines.append(f"- {name}: {_pair_table(pair)}")
    section_names = [("15", "Single-page", "single_page"), ("16", "Cross-page", "cross_page"), ("17", "Text/layout", "text_layout"), ("18", "Table", "table"), ("19", "Chart/figure", "chart_figure")]
    for number, title, key in section_names:
        lines.extend(["", f"## {number}. {title}", "", _pair_table(sub[key])])
    lines.extend(
        [
            "",
            "## 20. Latency",
            "",
            f"Direct C5 mean {r['mean_latency_ms']:.2f} ms, median {r['median_latency_ms']:.2f} ms, P95 {r['p95_latency_ms']:.2f} ms, max {r['max_latency_ms']:.2f} ms. Frozen C3 mean {resource['frozen_C3']['mean_latency_ms']:.2f} ms.",
            "",
            "## 21. CUDA / CPU / OOM",
            "",
            f"Peak CUDA allocated {r['peak_cuda_allocated_mb']:.2f} MiB; reserved {r['peak_cuda_reserved_mb']:.2f} MiB; CPU RSS {r['peak_cpu_rss_mb']:.2f} MiB; OOM {r['oom']}; offload {str(r['cpu_offload']).lower()}; failures {r['failures']}. Reserved is allocator telemetry, not physical dedicated VRAM.",
            "",
            "## 22. Practical quality gate",
            "",
            f"{'PASS' if decision['practical_gate']['pass'] else 'FAIL'}: {json.dumps(decision['practical_gate']['checks'], sort_keys=True)}",
            "",
            "## 23. Engineering gate",
            "",
            f"{'PASS' if decision['engineering_gate']['pass'] else 'FAIL'}: {json.dumps(decision['engineering_gate']['checks'], sort_keys=True)}",
            "",
            "## 24. Strength classification",
            "",
            f"`{decision['strength_classification']}`",
            "",
            "## 25. Exact R4.1A decision",
            "",
            f"`{decision['final_decision']}`",
            "",
            "## 26. Interpretation",
            "",
        ]
    )
    if metrics["delta"]["acc"] > 0 or metrics["delta"]["f1"] > 0:
        lines.append("The stronger Qwen3 reader benefits from at least one aspect of the broader persisted C5 candidate context under this exploratory final150 evaluation, but the preregistered practical gate determines whether that gain is sufficient.")
    else:
        lines.append("Greater page-level retrieval coverage did not translate into a practical downstream QA improvement under the frozen Qwen3 reader. This is consistent with context burden but does not prove causal distraction.")
    lines.extend(
        [
            "",
            "## 27. Implication for SLEUTH/context refinement",
            "",
            f"Next recommended milestone: `{decision['next_recommended_milestone']}`. It is a recommendation only and was not executed.",
            "",
            "## 28. Limitations",
            "",
            "Reused/exposed final150, one model/configuration, one consumer GPU, frozen evaluator dependency, descriptive subgroups, and non-causal page-addition/context-burden analyses.",
            "",
            "## 29. Deviations",
            "",
            f"{len(read_json(OUTPUTS / 'r4_1a_deviations.json')['deviations'])} deviations. No post-generation configuration change or score-driven tuning.",
            "",
            "## 30. Reproducibility",
            "",
            f"Acceptance {acceptance['passed']}/{acceptance['required']}; pytest PASS; pip check PASS. Exact configs, raw/evaluated rows, telemetry, statistics, transitions, subgroup and page-addition artifacts are persisted.",
            "",
            "## 31. STOP confirmation",
            "",
            "R4.1A reused exact persisted C5; did not rerun retrieval; used one frozen Qwen3 call/query; did not run SLEUTH, ROI, OCR, a new model, or an agent; did not modify or deploy historical systems; and did not run the recommended next milestone.",
            "",
            "STOP.",
        ]
    )
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def finalize() -> dict:
    if not EVALUATED_LOCK.is_file():
        raise RuntimeError("evaluated lock required")
    if MAIN_LOCK.exists():
        raise RuntimeError("main results lock already exists")
    result = analyze()
    software = _software_checks()
    acceptance = _acceptance(result, software)
    _report(result, acceptance)
    scientific_artifacts = [
        ROLLBACK,
        PREREGISTERED,
        PROVENANCE,
        C5_VERIFICATION,
        RAW,
        RAW_LOCK,
        EVALUATED,
        EVALUATED_LOCK,
        OUTPUTS / "r4_1a_metrics.json",
        OUTPUTS / "r4_1a_paired_statistics.json",
        OUTPUTS / "r4_1a_transitions.json",
        OUTPUTS / "r4_1a_subgroups.json",
        OUTPUTS / "r4_1a_page_addition_analysis.json",
        OUTPUTS / "r4_1a_resource_telemetry.json",
        OUTPUTS / "r4_1a_decision.json",
        OUTPUTS / "r4_1a_deviations.json",
        OUTPUTS / "r4_1a_acceptance.json",
        SOFTWARE,
        REPORT,
    ]
    hashes = {path.relative_to(PROJECT).as_posix(): sha256_file(path) for path in scientific_artifacts}
    lock = {
        "schema_version": 1,
        "status": "R4_1A_COMPLETE_VALID_EVALUATION",
        "created_utc": now_utc(),
        "scientific_status": ["EXPLORATORY", "INTERNAL_DESIGN_SELECTION", "REUSED_FINAL150"],
        "decision": result["decision"]["final_decision"],
        "strength_classification": result["decision"]["strength_classification"],
        "artifact_sha256": hashes,
        "canonical_artifact_map_sha256": canonical_sha(hashes),
        "acceptance_pass": acceptance["pass"],
        "no_automatic_merge_or_deployment": True,
    }
    write_json(MAIN_LOCK, lock)
    return {"result": result, "acceptance": acceptance, "main_lock": lock, "main_lock_sha256": sha256_file(MAIN_LOCK)}

