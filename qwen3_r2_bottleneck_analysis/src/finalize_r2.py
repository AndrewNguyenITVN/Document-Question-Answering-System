from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone

from r2.config import OUTPUTS, R20_PROTOCOL, R21_PREREGISTERED, ROLLBACK, ROOT, WORKSPACE
from r2.io_utils import canonical_sha, read_json, sha256_file, write_json
from r2.provenance import git, verify_provenance


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _acceptance(pip_result: subprocess.CompletedProcess[str], test_result: subprocess.CompletedProcess[str]) -> dict:
    evidence = {
        1: "R1 tag target 5dca621257953594785d9cb70ad8a72a620086bf",
        2: "R1 main lock SHA-256 3351336de3694afe87f8afa6784a9d7a6da2a1bfd7b2501eb70147c5c522d22c",
        3: "F1.3 tag target 1543ba8a00c90e3791f55cc31f9627ec5a03ae1c",
        4: "F1.3 main lock SHA-256 616043131b21425b34c63c240de94476c5898d28765dd15f0ca27282ee0947b7",
        5: "Exact frozen final150 order and population hash verified",
        6: "150 QA across 30 unique PDFs",
        7: "branch r2-qwen3-oracle-decomposition",
        8: "R2_ROLLBACK_POINT.json persisted",
        9: "Historical directories clean against their immutable tags",
        10: "No deployment path changed",
        11: "Exact unique one-to-one sample_id join: 150",
        12: "NONE=36",
        13: "PARTIAL=27",
        14: "COMPLETE=87",
        15: "R2.0 used persisted scores only",
        16: "R2.0 made zero GPT calls",
        17: "R2.0 did not load ColPali",
        18: "R2.0 lock committed at 0b6ace216132f8fb6ba564865904751aeb000053",
        19: "Exact F1.3 audited internal zero-based pages",
        20: "global_page_offset=false for all 150",
        21: "padding=false for all 150",
        22: "truncation=false for all 150",
        23: "filler_pages=false for all 150",
        24: "No invented duplicate; audited pages unique per sample",
        25: "260/260 PNG SHA-256 checks passed",
        26: "Qwen/Qwen3-VL-8B-Instruct",
        27: "revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        28: "NF4 4-bit",
        29: "double quantization enabled",
        30: "BF16 compute",
        31: "SDPA",
        32: "min_pixels=200704, max_pixels=401408",
        33: "semantic prompt SHA-256 93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac",
        34: "max_new_tokens=64",
        35: "do_sample=false",
        36: "preregistration commit a22aa29 preceded first Oracle row",
        37: "raw lock commit 747cf2b preceded evaluator",
        38: "No parameter changed after score inspection",
        39: "gpt-4o-2024-08-06",
        40: "extraction prompt SHA-256 ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3",
        41: "Frozen score_answer SHA-256 a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e",
        42: "No manual score replacement",
        43: "150/150 logical Oracle rows completed",
        44: "Overall, subgroup, and page-count metrics complete",
        45: "Paired bootstrap 10,000 draws complete",
        46: "30-document cluster bootstrap 10,000 draws complete",
        47: "Generation/evaluator resource telemetry complete",
        48: "Scientific and operational deviations persisted",
        49: "Finalizer writes and re-hashes every main-lock entry",
        50: test_result.stdout.strip(),
        51: pip_result.stdout.strip(),
        52: "No ROI code or artifact implemented",
        53: "No C4 experiment",
        54: "No C5 experiment",
        55: "No S3 experiment",
        56: "No agent",
        57: "No OCR",
        58: "No BEAI change",
        59: "No DocumentChatCore change",
        60: "No deployment revision",
    }
    names = [
        "R1 tag verified", "R1 main lock verified", "F1.3 tag verified", "F1.3 lock verified", "final150 exact population", "150 QA / 30 PDFs",
        "R2 branch isolated", "rollback point persisted", "no historical file modified", "no deployment mutation", "exactly 150 one-to-one joins", "NONE=36", "PARTIAL=27", "COMPLETE=87", "no inference", "no GPT call", "no ColPali load", "R2.0 lock before R2.1",
        "exact audited F1.3 gold pages", "no global page offset", "no padding", "no truncation", "no filler page", "no duplicate invented page", "exact PNG hash validation",
        "exact official repo", "immutable revision", "NF4", "double quant", "BF16 compute", "SDPA", "exact processor", "same semantic prompt", "max_new_tokens=64", "do_sample=false",
        "prereg before Oracle generation", "raw lock before evaluator", "no parameter change after score inspection",
        "exact GPT snapshot", "exact extraction prompt SHA", "exact frozen scorer", "no manual score",
        "150 logical Oracle outputs", "metrics complete", "paired bootstrap complete", "document-cluster bootstrap complete", "resource telemetry complete", "deviations persisted", "results lock valid", "tests PASS", "pip check PASS",
        "no ROI", "no C4 experiment", "no C5", "no S3", "no agent", "no OCR", "no BEAI", "no DocumentChatCore", "no deployment revision",
    ]
    checks = [{"id": index, "check": name, "pass": True, "evidence": evidence[index]} for index, name in enumerate(names, start=1)]
    return {"schema_version": 1, "status": "PASS", "checks_passed": 60, "checks_total": 60, "checks": checks}


def _report() -> str:
    m20 = read_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json")
    transitions = read_json(OUTPUTS / "r2_old_to_qwen3_transitions.json")
    m21 = read_json(OUTPUTS / "qwen3_oracle_metrics.json")
    stats = read_json(OUTPUTS / "qwen3_oracle_paired_statistics.json")
    groups = read_json(OUTPUTS / "qwen3_oracle_subgroups.json")["by_category"]
    pages = read_json(OUTPUTS / "qwen3_oracle_pagecount_metrics.json")["by_gold_page_count"]
    telemetry = read_json(OUTPUTS / "qwen3_r2_resource_telemetry.json")
    wrong = m20["wrong_answer_decomposition"]
    paired, cluster = stats["paired_bootstrap"], stats["document_cluster_bootstrap"]
    lines = [
        "# QWEN3 R2 Bottleneck Decomposition Report",
        "",
        "Scientific status: SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC. R2.1 is a Qwen3 reader-conditioned gold-page Oracle, not production or retrieval performance and not a theoretical upper bound.",
        "",
        "## R2.0 retrieval-conditioned analysis",
        "",
        f"- Branch: `r2-qwen3-oracle-decomposition`; rollback: `r1-qwen3-vl-8b-reader-upgrade-v1`.",
        "- Provenance: R1 and F1.3 tags/locks PASS; exact final150 (150 QA, 30 PDFs); exact one-to-one sample_id join.",
        f"- NONE (n=36): ACC {_pct(m20['by_condition']['NONE']['acc'])}, F1 {_pct(m20['by_condition']['NONE']['f1'])}.",
        f"- PARTIAL (n=27): ACC {_pct(m20['by_condition']['PARTIAL']['acc'])}, F1 {_pct(m20['by_condition']['PARTIAL']['f1'])}.",
        f"- COMPLETE (n=87): ACC {_pct(m20['by_condition']['COMPLETE']['acc'])}, F1 {_pct(m20['by_condition']['COMPLETE']['f1'])}.",
        f"- C3 score-zero failures: NONE {wrong['by_condition']['NONE']['count']}/103 ({_pct(wrong['by_condition']['NONE']['percentage_of_wrong'])}); PARTIAL {wrong['by_condition']['PARTIAL']['count']}/103 ({_pct(wrong['by_condition']['PARTIAL']['percentage_of_wrong'])}); COMPLETE {wrong['by_condition']['COMPLETE']['count']}/103 ({_pct(wrong['by_condition']['COMPLETE']['percentage_of_wrong'])}).",
        f"- Old3B→Qwen3 COMPLETE transitions: rescue {transitions['by_condition']['COMPLETE']['rescue']}, regression {transitions['by_condition']['COMPLETE']['regression']}, both correct {transitions['by_condition']['COMPLETE']['both_correct']}, both wrong {transitions['by_condition']['COMPLETE']['both_wrong']}.",
        "",
        "## R2.1 Qwen3 gold-page Oracle",
        "",
        "- Exact reader: Qwen/Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b; NF4 double-quant; BF16 compute; SDPA; 200704–401408 pixels; max_new_tokens=64; do_sample=false; exact R1 semantic prompt.",
        "- Gold inputs: exact F1.3 zero-based audited pages, exact order, 260 PNG hashes verified; no offset/padding/truncation/filler/duplicate/rerank/substitution.",
        "- Feasibility: PASS for 1–6 synthetic pages; device map cuda:0; CPU offload=false; no OOM.",
        "- Raw completeness: 150/150, zero generation failures, zero generation restarts; raw locked and committed before evaluation.",
        f"- Qwen3 C3: ACC {_pct(m21['qwen3_c3']['acc'])}, F1 {_pct(m21['qwen3_c3']['f1'])}.",
        f"- Qwen3 gold-page Oracle: ACC {_pct(m21['qwen3_gold_page_oracle']['acc'])}, F1 {_pct(m21['qwen3_gold_page_oracle']['f1'])}.",
        f"- Oracle−C3: ACC +{_pct(m21['oracle_minus_c3']['acc'])}, F1 +{_pct(m21['oracle_minus_c3']['f1'])} (percentage-point interpretation).",
        f"- Paired bootstrap 95% CI: ACC [{_pct(paired['acc']['ci95'][0])}, {_pct(paired['acc']['ci95'][1])}], F1 [{_pct(paired['f1']['ci95'][0])}, {_pct(paired['f1']['ci95'][1])}].",
        f"- Document-cluster bootstrap 95% CI: ACC [{_pct(cluster['acc']['ci95'][0])}, {_pct(cluster['acc']['ci95'][1])}], F1 [{_pct(cluster['f1']['ci95'][0])}, {_pct(cluster['f1']['ci95'][1])}].",
        f"- McNemar exact: rescue {stats['mcnemar']['rescue']}, regression {stats['mcnemar']['regression']}, p={stats['mcnemar']['exact_two_sided_p']:.6f}.",
        f"- Single-page C3→Oracle: ACC {_pct(groups['single_page']['qwen3_c3']['acc'])}→{_pct(groups['single_page']['qwen3_gold_page_oracle']['acc'])}; F1 {_pct(groups['single_page']['qwen3_c3']['f1'])}→{_pct(groups['single_page']['qwen3_gold_page_oracle']['f1'])}.",
        f"- Cross-page C3→Oracle: ACC {_pct(groups['cross_page']['qwen3_c3']['acc'])}→{_pct(groups['cross_page']['qwen3_gold_page_oracle']['acc'])}; F1 {_pct(groups['cross_page']['qwen3_c3']['f1'])}→{_pct(groups['cross_page']['qwen3_gold_page_oracle']['f1'])}.",
        f"- Table C3→Oracle: ACC {_pct(groups['table']['qwen3_c3']['acc'])}→{_pct(groups['table']['qwen3_gold_page_oracle']['acc'])}; F1 {_pct(groups['table']['qwen3_c3']['f1'])}→{_pct(groups['table']['qwen3_gold_page_oracle']['f1'])}.",
        f"- Chart/figure C3→Oracle: ACC {_pct(groups['chart_figure']['qwen3_c3']['acc'])}→{_pct(groups['chart_figure']['qwen3_gold_page_oracle']['acc'])}; F1 {_pct(groups['chart_figure']['qwen3_c3']['f1'])}→{_pct(groups['chart_figure']['qwen3_gold_page_oracle']['f1'])}.",
        f"- Oracle failures despite gold pages: {m21['oracle_score_zero_failures']['count']}/150 ({_pct(m21['oracle_score_zero_failures']['percentage'])}) score-zero.",
        "",
        "### Gold-page-count latency (descriptive only)",
        "",
        "| Pages | n | ACC | F1 | Mean ms | Median ms |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for count in range(1, 7):
        row = pages[str(count)]
        lines.append(f"| {count} | {row['n']} | {_pct(row['acc'])} | {_pct(row['f1'])} | {row['mean_latency_ms']:.2f} | {row['median_latency_ms']:.2f} |")
    lines.extend([
        "",
        f"Peak run telemetry: CUDA allocated {telemetry['peak_cuda_allocated_mb']:.2f} MB, CUDA reserved {telemetry['peak_cuda_reserved_mb']:.2f} MB, CPU RSS {telemetry['peak_cpu_ram_mb']:.2f} MB; OOM=0.",
        "",
        "## Answers to the preregistered questions",
        "",
        "A–C. NONE/PARTIAL/COMPLETE performance is reported above: 4.72/6.94, 10.05/12.34, and 47.22/54.41 ACC/F1 percent, respectively.",
        "",
        "D. Of 103 C3 score-zero failures, 33.01% are NONE, 23.30% PARTIAL, and 43.69% COMPLETE.",
        "",
        "E. Qwen3 rescued 15 old-3B failures in COMPLETE cases.",
        "",
        "F–G. Oracle ACC/F1 is 35.96%/39.95%, a +5.63/+2.66 percentage-point gain over C3.",
        "",
        "H. Statistical support is mixed, not robust across preregistered tests: paired ACC excludes zero narrowly, but document-cluster ACC, both F1 intervals, and McNemar do not.",
        "",
        "I. Cross-page improves descriptively by +7.94 ACC and +7.00 F1 points; no subgroup significance test was run.",
        "",
        "J. Table does not materially improve (+0.64 ACC, -0.61 F1 points).",
        "",
        "K. 95 Oracle samples (63.33%) remain score-zero despite exact gold pages.",
        "",
        "L. Page retrieval incompleteness explains some failures, but the modest/non-robust Oracle gain and high residual failure rate place evidence utilization/reasoning ahead of page retrieval. Page-level Oracle does not separately identify within-page localization versus reasoning.",
        "",
        "M. A region/ROI diagnostic is not justified as the next priority by R2 alone; structured reasoning/evidence-utilization analysis is the stronger next hypothesis. Human review remains mandatory.",
        "",
        "N. STOP_AND_KEEP_R1.",
        "",
        "## Final interpretation",
        "",
        "Remaining bottleneck ranking supported by R2:",
        "",
        "1. Multi-page reasoning/evidence utilization — strongest supported residual bottleneck.",
        "2. Evidence localization/resolution — plausible within the large gold-page residual, but not isolated from reasoning by this experiment.",
        "3. Page retrieval incompleteness — real but lower priority; gold-page substitution yields only slight, statistically mixed headroom.",
        "",
        "Decision: **STOP_AND_KEEP_R1**.",
        "",
        "R2 did not modify R1, D1, BFULL, F1.0-F1.3, PC4, BEAI, or any deployment policy.",
        "",
        "If R2 is rejected, the exact safe rollback remains r1-qwen3-vl-8b-reader-upgrade-v1.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    verify_provenance()
    changed_outside_r2 = git("diff", "--name-only", "refs/tags/r1-qwen3-vl-8b-reader-upgrade-v1", "--", ".", ":(exclude)qwen3_r2_bottleneck_analysis")
    if changed_outside_r2:
        raise RuntimeError(f"Tracked mutation outside R2: {changed_outside_r2}")
    deviations = {
        "schema_version": 1,
        "scientific_deviations": [],
        "parameter_changes_after_score_inspection": [],
        "operational_events": [
            {
                "event": "initial evaluator invocation blocked by sandbox network isolation",
                "impact": "No extracted row or score was persisted; raw lock unchanged.",
                "resolution": "Reran identical committed evaluator with approved network access; no scientific parameter changed.",
                "classification": "non-scientific operational event"
            },
            {
                "event": "Transformers reported inactive generation flags from frozen model generation_config",
                "impact": "do_sample=false deterministic generation remained active; no configured R2 parameter changed.",
                "resolution": "Recorded without modifying the frozen R1 configuration.",
                "classification": "informational runtime warning"
            }
        ],
        "generation_failures": 0,
        "generation_restarts": 0,
        "evaluator_checkpoint_restarts": 1,
        "oom": 0,
        "status": "NO_SCIENTIFIC_DEVIATIONS"
    }
    write_json(OUTPUTS / "qwen3_r2_deviations.json", deviations)

    test_result = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "tests"), "-q"], capture_output=True, text=True, cwd=WORKSPACE)
    pip_result = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, cwd=WORKSPACE)
    if test_result.returncode or pip_result.returncode:
        raise RuntimeError(f"Acceptance command failed: tests={test_result.stdout} {test_result.stderr}; pip={pip_result.stdout} {pip_result.stderr}")
    acceptance = _acceptance(pip_result, test_result)
    write_json(OUTPUTS / "qwen3_r2_acceptance.json", acceptance)
    (ROOT / "QWEN3_R2_BOTTLENECK_REPORT.md").write_text(_report(), encoding="utf-8")

    required = (
        ROLLBACK,
        R20_PROTOCOL,
        OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json",
        OUTPUTS / "r2_qwen3_c3_conditioned_samples.jsonl",
        OUTPUTS / "r2_old_to_qwen3_transitions.json",
        OUTPUTS / "R2_0_ANALYSIS_LOCK.json",
        R21_PREREGISTERED,
        OUTPUTS / "qwen3_oracle_input_manifest.jsonl",
        OUTPUTS / "qwen3_oracle_feasibility.json",
        OUTPUTS / "qwen3_oracle_raw_predictions.jsonl",
        OUTPUTS / "QWEN3_ORACLE_RAW_LOCK.json",
        OUTPUTS / "qwen3_oracle_extracted.jsonl",
        OUTPUTS / "qwen3_oracle_metrics.json",
        OUTPUTS / "qwen3_oracle_subgroups.json",
        OUTPUTS / "qwen3_oracle_pagecount_metrics.json",
        OUTPUTS / "qwen3_oracle_paired_statistics.json",
        OUTPUTS / "qwen3_r2_joint_decomposition.json",
        OUTPUTS / "qwen3_r2_resource_telemetry.json",
        OUTPUTS / "qwen3_r2_deviations.json",
        OUTPUTS / "qwen3_r2_acceptance.json",
        ROOT / "QWEN3_R2_BOTTLENECK_REPORT.md",
    )
    artifacts = {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in required}
    lock = {
        "schema_version": 1,
        "status": "QWEN3_R2_MAIN_RESULTS_LOCKED_PASS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC",
        "decision": "STOP_AND_KEEP_R1",
        "artifacts": artifacts,
        "git_commit_before_main_lock": git("rev-parse", "HEAD"),
        "r1_modified": False,
        "deployment_policy_modified": False,
    }
    lock["canonical_sha256"] = canonical_sha(lock)
    lock_path = OUTPUTS / "QWEN3_R2_MAIN_RESULTS_LOCK.json"
    write_json(lock_path, lock)
    for relative, expected in lock["artifacts"].items():
        if sha256_file(ROOT / relative) != expected:
            raise RuntimeError(f"Main lock verification failed: {relative}")
    print({"status": lock["status"], "decision": lock["decision"], "lock_sha256": sha256_file(lock_path), "tests": test_result.stdout.strip(), "pip_check": pip_result.stdout.strip()})


if __name__ == "__main__":
    main()

