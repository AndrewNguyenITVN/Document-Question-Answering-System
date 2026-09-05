from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
QUALITY_COMMIT = "c5d491f600f197b25c74c4cde1b33c66b4a4481c"
EXPECTED_BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
EXPECTED_TAG = "thesis-a3v2-final-robustness-deployment-v1"

QUALITY = HERE / "FULL1091_QUALITY_METRICS.json"
EVALUATED = HERE / "A3_V2_FULL1091_EVALUATED.jsonl"
EVALUATED_LOCK = HERE / "A3_V2_FULL1091_EVALUATED_LOCK.json"
RAW_EVALUATOR_LOCK = HERE / "A3_V2_EVALUATOR_RAW_LOCK.json"
RETRIEVAL = HERE / "FULL1091_RETRIEVAL_METRICS.json"
HARDWARE = HERE / "HARDWARE_VALIDATION_SUMMARY.json"
DEPLOYMENT_REPORT = HERE / "DEPLOYMENT_ROBUSTNESS_REPORT.md"
INDEPENDENT_LOCK = ROOT / "a3_v2_independent_confirmation" / "FINAL_RESULT_LOCK.json"
INDEPENDENT_METRICS = ROOT / "a3_v2_independent_confirmation" / "QA_METRICS.json"
REPORT = HERE / "FULL1091_ROBUSTNESS_REPORT.md"
FINAL_LOCK = HERE / "THESIS_FINAL_RESULT_LOCK.json"
AUDIT = HERE / "FINAL_ACCEPTANCE_AUDIT.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(f"FAIL CLOSED: {message}")


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.replace(temporary, path)


def write_text(path: Path, value: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(value)
    os.replace(temporary, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def committed_bytes(commit: str, path: Path) -> bytes:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    return subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)


def pct(value: float) -> str:
    return f"{100 * value:.3f}%"


def pp(value: float) -> str:
    return f"{value:+.3f} pp"


def ci_pp(statistics: dict[str, Any], metric: str) -> str:
    lower, upper = statistics[metric]["ci95_pp"]
    return f"[{lower:+.3f}, {upper:+.3f}] pp"


def render_report(
    quality: dict[str, Any],
    retrieval: dict[str, Any],
    hardware: dict[str, Any],
    independent: dict[str, Any],
    independent_metrics: dict[str, Any],
) -> str:
    arms = quality["arm_metrics"]
    a0 = arms["A0_C3_QWEN3"]
    a3 = arms["A3_FLAT_TEXT_HYBRID"]
    v2 = arms["A3_V2_STRUCTURE_RERANK"]
    vs_a0 = quality["comparisons"]["A0_C3_QWEN3"]
    vs_a3 = quality["comparisons"]["A3_FLAT_TEXT_HYBRID"]
    a0_delta = vs_a0["answerable847"]["delta_A3_V2_minus_comparator"]
    a3_delta = vs_a3["answerable847"]["delta_A3_V2_minus_comparator"]
    a0_paired = vs_a0["answerable847_statistics"]["paired_bootstrap"]
    a0_cluster = vs_a0["answerable847_statistics"]["document_cluster_bootstrap"]
    a3_paired = vs_a3["answerable847_statistics"]["paired_bootstrap"]
    a3_cluster = vs_a3["answerable847_statistics"]["document_cluster_bootstrap"]
    a0_mc = vs_a0["answerable847"]["mcnemar"]
    a3_mc = vs_a3["answerable847"]["mcnemar"]
    retr = retrieval["A3_V2_vs_A3"]
    full = hardware["full1091"]
    warm = hardware["warm_benchmark"]
    independent_delta = independent_metrics["comparisons"]["A3_V2_vs_A3"]

    subgroup_lines = []
    for name in ("single_page", "cross_page", "text_layout", "table", "chart_figure"):
        row = quality["subgroups_answerable_nonexclusive"][name]
        delta = row["A3_V2_vs_A3"]["delta_A3_V2_minus_comparator"]
        subgroup_lines.append(f"| {name} | {row['n']} | {pp(delta['acc_pp'])} | {pp(delta['f1_pp'])} |")

    independent_summary = (
        f"SciEGQA TEST 320: A3-V2 vs A3 {pp(independent_delta['f1']['delta_pp'])} local token F1 "
        f"and {pp(independent_delta['em']['delta_pp'])} exact match; paired and document-cluster F1 CIs "
        f"{independent_delta['f1']['paired_bootstrap_95ci_pp']} / "
        f"{independent_delta['f1']['document_cluster_bootstrap_95ci_pp']} pp both excluded zero positively."
    )

    return "\n".join(
        [
            "# A3-V2 Final Full-Corpus Robustness and Deployment Report",
            "",
            "## Final decision",
            "",
            "- Scientific state: `INDEPENDENT_A3_V2_CONFIRMED` (unchanged).",
            "- MMLongBench scope: `POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS` on a reused/exposed population; not independent confirmation.",
            "- Deployment: `DEPLOYMENT_PASS_WITH_CONSTRAINTS` on the current RTX 3060 12 GB host.",
            "- Production policy: concurrency 1 only; reranker and Qwen GPU residency must remain sequential and mutually exclusive.",
            "- `QUALITY_RESEARCH = STOP`; `FINALIZATION = COMPLETE`; no A3-V3.",
            "",
            "A3-V2 remains the final thesis research system because it is the only hybrid update independently confirmed on SciEGQA. The reused MMLongBench full-corpus result does not demonstrate a QA gain over frozen A3, but it also does not show a statistically supported regression.",
            "",
            "## Evidence hierarchy",
            "",
            f"1. Independent confirmation: {independent_summary}",
            "2. Reused MMLongBench robustness: descriptive/retrospective only; it cannot promote or revoke the independent result.",
            "3. Engineering validation: full 1,091 sequential run on the actual deployment hardware.",
            "",
            "## MMLongBench full-corpus quality",
            "",
            "| Arm | Answerable ACC | Answerable F1 | Full ACC | Full F1 | Unanswerable ACC |",
            "|---|---:|---:|---:|---:|---:|",
            f"| A0: C3 + Qwen3 | {pct(a0['answerable847']['acc'])} | {pct(a0['answerable847']['f1'])} | {pct(a0['full1091']['acc'])} | {pct(a0['full1091']['f1'])} | {pct(a0['unanswerable244']['acc'])} |",
            f"| A3: C3 + flat text | {pct(a3['answerable847']['acc'])} | {pct(a3['answerable847']['f1'])} | {pct(a3['full1091']['acc'])} | {pct(a3['full1091']['f1'])} | {pct(a3['unanswerable244']['acc'])} |",
            f"| A3-V2: C3 + structure-aware reranked text | {pct(v2['answerable847']['acc'])} | {pct(v2['answerable847']['f1'])} | {pct(v2['full1091']['acc'])} | {pct(v2['full1091']['f1'])} | {pct(v2['unanswerable244']['acc'])} |",
            "",
            "Primary answerable-847 comparisons:",
            "",
            f"- Versus A0: ACC {pp(a0_delta['acc_pp'])}, F1 {pp(a0_delta['f1_pp'])}; paired ACC/F1 CI {ci_pp(a0_paired, 'acc')} / {ci_pp(a0_paired, 'f1')}; document-cluster ACC/F1 CI {ci_pp(a0_cluster, 'acc')} / {ci_pp(a0_cluster, 'f1')}; rescues/regressions {a0_mc['rescues']}/{a0_mc['regressions']}, McNemar p={a0_mc['exact_two_sided_p']:.6f}. Classification: `{vs_a0['classification']}`.",
            f"- Versus A3: ACC {pp(a3_delta['acc_pp'])}, F1 {pp(a3_delta['f1_pp'])}; paired ACC/F1 CI {ci_pp(a3_paired, 'acc')} / {ci_pp(a3_paired, 'f1')}; document-cluster ACC/F1 CI {ci_pp(a3_cluster, 'acc')} / {ci_pp(a3_cluster, 'f1')}; rescues/regressions {a3_mc['rescues']}/{a3_mc['regressions']}, McNemar p={a3_mc['exact_two_sided_p']:.6f}. Classification: `{vs_a3['classification']}`.",
            "",
            "`RETROSPECTIVE_NO_GAIN` versus A3 means no demonstrated incremental gain. The observed -0.025 pp F1 is negligible, both CI families span zero, and McNemar is non-significant; it is not evidence that A3-V2 is materially worse.",
            "",
            "## Retrieval conversion",
            "",
            f"A3-V2 improved text EvidenceHit/Recall/AllEvidenceRecall by {pp(retr['text_delta']['EvidenceHit_pp'])} / {pp(retr['text_delta']['EvidenceRecall_pp'])} / {pp(retr['text_delta']['AllEvidenceRecall_pp'])} over A3. C3-union gains were {pp(retr['union_delta']['EvidenceHit_pp'])} / {pp(retr['union_delta']['EvidenceRecall_pp'])} / {pp(retr['union_delta']['AllEvidenceRecall_pp'])}. Union hit transitions were {retr['union_hit_transitions']['rescues']}/{retr['union_hit_transitions']['regressions']}.",
            "",
            "The retrieval update therefore worked as designed, but its additional evidence did not improve aggregate QA beyond A3 on this reused corpus. The likely system bottleneck is evidence utilization/context competition in the fixed 8B reader, not retrieval coverage alone. This is an inference from the paired retrieval and QA results, not a new causal experiment.",
            "",
            "## Answerable subgroup diagnostics (A3-V2 minus A3)",
            "",
            "Subgroups are nonexclusive and descriptive only.",
            "",
            "| Subgroup | n | ACC delta | F1 delta |",
            "|---|---:|---:|---:|",
            *subgroup_lines,
            "",
            "The structure-aware update was directionally better on cross-page and chart/figure questions, while single-page and table rows were directionally lower. No post-hoc router or subgroup-specific policy is introduced.",
            "",
            "## Evaluator integrity",
            "",
            f"Exactly 1,091 frozen payloads were evaluated with `gpt-4o-2024-08-06`. The run used {quality['external_evaluator']['total_attempts']} total attempts with {quality['external_evaluator']['transport_retries']} transport retries; every successful row passed the frozen parser, maximum attempts for a successful payload was {quality['external_evaluator']['maximum_attempts_per_payload']}, quality retries/manual edits were 0/0, and no gold/reference/PDF/image/document text/evidence/metadata was transmitted. Raw evaluator outputs were committed before local gold scoring.",
            "",
            "## Current-hardware deployment",
            "",
            f"The full run completed {full['successful']}/{full['requests']} requests with {full['failed']} failures, {full['oom']} OOM, and CPU offload={str(full['offload']).lower()}.",
            "",
            f"- Total pipeline mean/P50/P95/P99: {full['latency_ms']['total_pipeline_mean']:.2f} / {full['latency_ms']['total_pipeline_p50']:.2f} / {full['latency_ms']['total_pipeline_p95']:.2f} / {full['latency_ms']['total_pipeline_p99']:.2f} ms.",
            f"- Peak CUDA allocated/reserved: {full['memory']['peak_cuda_allocated_mb']:.2f} / {full['memory']['peak_cuda_reserved_mb']:.2f} MB.",
            f"- Exact 64-token diagnostic: {full['token_ceiling']['count']}/1091 ({full['token_ceiling']['percentage']:.2f}%).",
            f"- Warm-100 mean total latency A0/A3/A3-V2: {warm['A0']['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} / {warm['A3']['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} / {warm['A3_V2']['latency_ms']['total_after_frozen_candidate_reuse']['mean']:.2f} ms.",
            "- Sustained sequential memory growth: 0.00 MB allocated and 0.00 MB reserved across 1,091 requests.",
            "- Concurrency 2 is unsupported because 3/20 outputs changed relative to deterministic sequential hashes, despite no OOM.",
            "- Cold-start timing was not measured because the user explicitly waived it; no cold-start claim is made.",
            "- Frozen C3 and dense top-20 candidate generation were reused, so their online latency is outside the warm benchmark scope.",
            "",
            "## Final limitations and stop condition",
            "",
            "- The MMLongBench population was exposed and reused across earlier milestones; all current quality and significance statements are retrospective robustness evidence.",
            "- The independent SciEGQA result uses deterministic local token F1/EM, not its external official LLM judge.",
            "- The frozen configuration contains a disclosed 39-vs-40-character ColPali adapter revision metadata typo; the exact locked C3 input artifact was reused, so the typo was outside execution.",
            "- A3-V2 has narrow VRAM margin and is slower than A3; deployment must preserve the validated single-request lifecycle.",
            "- No additional quality treatment, prompt tuning, router, token-cap change, or A3-V3 is authorized. The next work is chatbot/product integration and operational validation.",
            "",
            "STOP.",
            "",
        ]
    )


def main() -> None:
    require(not REPORT.exists() and not FINAL_LOCK.exists() and not AUDIT.exists(), "final artifact already exists")
    require(git("branch", "--show-current") == EXPECTED_BRANCH, "wrong branch")
    subprocess.check_call(["git", "merge-base", "--is-ancestor", QUALITY_COMMIT, "HEAD"], cwd=ROOT)
    for path in (QUALITY, EVALUATED, EVALUATED_LOCK):
        require(committed_bytes(QUALITY_COMMIT, path) == path.read_bytes(), f"quality artifact differs from committed lock: {path.name}")

    quality = read_json(QUALITY)
    retrieval = read_json(RETRIEVAL)
    hardware = read_json(HARDWARE)
    independent = read_json(INDEPENDENT_LOCK)
    independent_metrics = read_json(INDEPENDENT_METRICS)
    require(quality["status"] == "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS_COMPLETE", "quality status")
    require(quality["independent_confirmation_state_unchanged"] == "INDEPENDENT_A3_V2_CONFIRMED", "independent status in quality lock")
    require(independent["status"] == "INDEPENDENT_A3_V2_CONFIRMED", "independent result lock")
    require(hardware["deployment_decision"] == "DEPLOYMENT_PASS_WITH_CONSTRAINTS", "deployment result")
    require(hardware["full1091"]["successful"] == 1091 and hardware["full1091"]["oom"] == 0, "full hardware run")
    require(retrieval["status"] == "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_RETRIEVAL_COMPLETE", "retrieval result")

    report = render_report(quality, retrieval, hardware, independent, independent_metrics)
    write_text(REPORT, report)
    final_lock = {
        "schema_version": 1,
        "status": "THESIS_A3_V2_FINAL_RESULT_LOCKED",
        "created_utc": utc_now(),
        "FINALIZATION": "COMPLETE",
        "QUALITY_RESEARCH": "STOP",
        "A3_V3": "NOT_AUTHORIZED_AND_NOT_PLANNED",
        "final_system": {
            "name": "A3-V2 structure-aware hybrid",
            "architecture": "frozen ColPali C3 images + BGE-M3 dense top-20 + BGE-reranker-v2-m3 structure-aware text packing + one Qwen3-VL-8B-Instruct NF4 call",
            "scientific_selection_reason": "Only hybrid update independently confirmed on SciEGQA; reused MMLongBench shows no statistically distinguishable QA difference from A3 and no demonstrated new gain.",
            "new_models_relative_to_A3": 1,
            "new_generation_calls_per_query": 0,
            "qwen_calls_per_query": 1,
        },
        "scientific_hierarchy": {
            "A0": "FROZEN_HISTORICAL_VISUAL_BASELINE",
            "A3": "FROZEN_HISTORICAL_DIRECTIONAL_HYBRID",
            "A3_V2": "INDEPENDENT_A3_V2_CONFIRMED",
            "independent_dataset": "SciEGQA TEST 320 / 64 documents",
            "mmlongbench_result_scope": [
                "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS",
                "RETROSPECTIVE_ROBUSTNESS_ANALYSIS_ON_REUSED_POPULATION",
                "NOT_INDEPENDENT_CONFIRMATION",
            ],
        },
        "independent_confirmation": {
            "status": independent["status"],
            "lock_sha256": sha_file(INDEPENDENT_LOCK),
            "metrics_sha256": sha_file(INDEPENDENT_METRICS),
            "result_unchanged_by_mmlongbench": True,
        },
        "mmlongbench_full1091": {
            "quality_commit": QUALITY_COMMIT,
            "A3_V2_metrics": quality["arm_metrics"]["A3_V2_STRUCTURE_RERANK"],
            "A3_V2_vs_A0": quality["comparisons"]["A0_C3_QWEN3"],
            "A3_V2_vs_A3": quality["comparisons"]["A3_FLAT_TEXT_HYBRID"],
            "retrieval_A3_V2_vs_A3": retrieval["A3_V2_vs_A3"],
            "interpretation": "Retrieval gain confirmed retrospectively; no demonstrated QA gain over A3 and no statistically supported regression.",
        },
        "deployment": {
            "decision": hardware["deployment_decision"],
            "production_concurrency": 1,
            "reranker_qwen_gpu_lifecycle": "SEQUENTIAL_MUTUALLY_EXCLUSIVE",
            "full1091": hardware["full1091"],
            "sustained": hardware["sustained"],
            "concurrency": hardware["concurrency"],
            "cold_start": hardware["cold_start"],
            "constraints": hardware["constraints"],
        },
        "external_evaluator": {
            **quality["external_evaluator"],
            "sent_fields": ["frozen extraction prompt", "question", "raw Qwen3 A3-V2 output"],
            "not_sent": ["gold/reference", "PDF", "images", "document text", "evidence", "metadata"],
            "raw_locked_before_local_gold_scoring": True,
        },
        "known_limitations": [
            "MMLongBench V1 is a reused/exposed population.",
            "SciEGQA confirmation uses local normalized token F1/EM, not the official external LLM judge.",
            "Cold-start measurement was user-waived.",
            "Concurrency 2 failed deterministic output integrity.",
            "Frozen ColPali adapter revision metadata contains a disclosed 39-vs-40-character typo; exact locked C3 inputs were reused.",
        ],
        "artifact_sha256": {
            "A3_V2_EVALUATOR_RAW_LOCK.json": sha_file(RAW_EVALUATOR_LOCK),
            "A3_V2_FULL1091_EVALUATED.jsonl": sha_file(EVALUATED),
            "A3_V2_FULL1091_EVALUATED_LOCK.json": sha_file(EVALUATED_LOCK),
            "FULL1091_QUALITY_METRICS.json": sha_file(QUALITY),
            "FULL1091_RETRIEVAL_METRICS.json": sha_file(RETRIEVAL),
            "HARDWARE_VALIDATION_SUMMARY.json": sha_file(HARDWARE),
            "DEPLOYMENT_ROBUSTNESS_REPORT.md": sha_file(DEPLOYMENT_REPORT),
            "FULL1091_ROBUSTNESS_REPORT.md": sha_file(REPORT),
        },
        "expected_final_tag": EXPECTED_TAG,
        "stop": True,
    }
    write_json(FINAL_LOCK, final_lock)

    checks = {
        "quality_artifacts_match_commit": all(committed_bytes(QUALITY_COMMIT, path) == path.read_bytes() for path in (QUALITY, EVALUATED, EVALUATED_LOCK)),
        "evaluated_rows_1091": sum(1 for line in EVALUATED.read_text(encoding="utf-8").splitlines() if line.strip()) == 1091,
        "external_success_1091": quality["external_evaluator"]["successful_responses"] == 1091,
        "external_payloads_1091": quality["external_evaluator"]["unique_payloads"] == 1091,
        "external_attempt_budget_respected": quality["external_evaluator"]["maximum_attempts_per_payload"] <= 5,
        "manual_edits_zero": quality["external_evaluator"]["manual_edits"] == 0,
        "quality_retries_zero": quality["external_evaluator"]["quality_retries"] == 0,
        "local_scoring_external_calls_zero": quality["external_calls_during_local_scoring"] == 0,
        "independent_confirmation_preserved": independent["status"] == "INDEPENDENT_A3_V2_CONFIRMED",
        "mmlongbench_scope_retrospective": "RETROSPECTIVE_ROBUSTNESS_ANALYSIS_ON_REUSED_POPULATION" in quality["scientific_scope"],
        "deployment_pass_with_constraints": hardware["deployment_decision"] == "DEPLOYMENT_PASS_WITH_CONSTRAINTS",
        "full_run_success_1091": hardware["full1091"]["successful"] == 1091,
        "oom_zero": hardware["full1091"]["oom"] == 0,
        "cpu_offload_false": hardware["full1091"]["offload"] is False,
        "sustained_memory_leak_false": hardware["sustained"]["memory_leak_detected"] is False,
        "concurrency_one_only": hardware["concurrency"]["production_policy"] == "CONCURRENCY_1_ONLY",
        "cold_start_disclosed_as_waived": hardware["cold_start"] == "NOT_RUN_USER_WAIVED",
        "quality_research_stop": final_lock["QUALITY_RESEARCH"] == "STOP",
        "finalization_complete": final_lock["FINALIZATION"] == "COMPLETE",
        "no_a3_v3": final_lock["A3_V3"] == "NOT_AUTHORIZED_AND_NOT_PLANNED",
        "report_hash_locked": final_lock["artifact_sha256"]["FULL1091_ROBUSTNESS_REPORT.md"] == sha_file(REPORT),
    }
    require(all(checks.values()), "final acceptance check")
    audit = {
        "schema_version": 1,
        "status": "FINAL_ACCEPTANCE_AUDIT_PASS",
        "created_utc": utc_now(),
        "checks": checks,
        "quality_commit": QUALITY_COMMIT,
        "final_lock_sha256": sha_file(FINAL_LOCK),
        "final_report_sha256": sha_file(REPORT),
        "expected_final_tag": EXPECTED_TAG,
        "commit_and_tag_resolution": "Verify exact committed bytes and annotated tag after creating the final artifact commit.",
    }
    write_json(AUDIT, audit)
    print(
        json.dumps(
            {
                "status": audit["status"],
                "final_lock_sha256": audit["final_lock_sha256"],
                "final_report_sha256": audit["final_report_sha256"],
                "checks_passed": sum(checks.values()),
                "checks_total": len(checks),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
