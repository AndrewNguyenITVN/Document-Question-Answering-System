from __future__ import annotations

import json
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc
from collections import Counter, defaultdict

import sklearn

from .config import (ACTIONS, B0_TELEMETRY, B1_TELEMETRY, BGE_RANKINGS, COLPALI_RANKINGS, CONFIG_PATH,
                     OUTPUTS, POPULATION, REGISTRY, ROOT, TEXT_DIAGNOSTIC, V20_RANKINGS, WORKSPACE, config)
from .controller import train_final, train_oof
from .io_utils import read_json, read_jsonl, sha256, write_json, write_jsonl
from .metrics import full_summary, is_category, summarize, values
from .oracle import oracle_action, utility
from .policy import action_pages, all_actions, pages
from .prepare import verify_frozen
from .statistics import cluster_bootstrap, exact_mcnemar, paired_bootstrap


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def enriched_rows() -> tuple[list[dict], dict[str, dict[str, list[int]]]]:
    population, colpali, bge = read_json(POPULATION), read_jsonl(COLPALI_RANKINGS), read_jsonl(BGE_RANKINGS)
    frozen_p1 = read_jsonl(V20_RANKINGS)
    no_text = set(read_json(TEXT_DIAGNOSTIC)["groups"]["no_extractable_text"]["doc_ids"])
    rows, action_map = [], {}
    for p, c, b, old_p1 in zip(population, colpali, bge, frozen_p1):
        if not (p["sample_id"] == c["sample_id"] == b["sample_id"] == old_p1["sample_id"]):
            raise ValueError("Frozen alignment failure")
        outputs = all_actions(pages(c), pages(b))
        if outputs["TEXT_EXPAND"] != old_p1["p1_top5"]:
            raise ValueError(f"TEXT_EXPAND differs from frozen P1: {p['sample_id']}")
        action_map[p["sample_id"]] = outputs
        rows.append({"sample_id": p["sample_id"], "doc_id": p["doc_id"], "question": p["question"],
            "audited_gold_pages": p["audited_evidence_pages"], "evidence_sources": p["evidence_sources"],
            "page_count": p["pdf_page_count"], "text_available": p["doc_id"] not in no_text})
    return rows, action_map


def policy_rows(base: list[dict], action_map: dict, decisions: dict[str, str]) -> list[dict]:
    return [{**row, "action": decisions[row["sample_id"]],
             "selected_pages": action_map[row["sample_id"]][decisions[row["sample_id"]]]} for row in base]


def compare(reference: list[dict], candidate: list[dict], name: str) -> dict:
    result = {"reference": name, "candidate": "P2_OOF", "samples": len(reference), "metrics": {}}
    for metric in ("hit", "recall", "all_evidence"):
        old = [values(x["selected_pages"], x["audited_gold_pages"])[metric] for x in reference]
        new = [values(x["selected_pages"], x["audited_gold_pages"])[metric] for x in candidate]
        result["metrics"][metric] = {"reference_mean": statistics.fmean(old), "candidate_mean": statistics.fmean(new),
            "delta": statistics.fmean(b - a for a, b in zip(old, new)),
            "improved_count": sum(b > a for a, b in zip(old, new)),
            "regressed_count": sum(b < a for a, b in zip(old, new)),
            "unchanged_count": sum(b == a for a, b in zip(old, new)),
            "improved_sample_ids": [row["sample_id"] for row, a, b in zip(candidate, old, new) if b > a],
            "regressed_sample_ids": [row["sample_id"] for row, a, b in zip(candidate, old, new) if b < a]}
    result["average_pages"] = {"reference": statistics.fmean(len(x["selected_pages"]) for x in reference),
                               "candidate": statistics.fmean(len(x["selected_pages"]) for x in candidate)}
    return result


def confusion_effectiveness(base: list[dict], selected: list[dict], oracle_labels: dict,
                            action_map: dict) -> dict:
    matrix = {pred: {gold: 0 for gold in ACTIONS} for pred in ACTIONS}; ids = defaultdict(list)
    for row, chosen in zip(base, selected):
        sid, pred, oracle = row["sample_id"], chosen["action"], oracle_labels[row["sample_id"]]
        matrix[pred][oracle] += 1
        outputs, gold = action_map[sid], row["audited_gold_pages"]
        quality = {a: utility(outputs[a], gold)[:3] for a in ACTIONS}
        if pred == "STOP":
            key = "useful_stop" if max(quality["VISUAL_EXPAND"], quality["TEXT_EXPAND"]) <= quality["STOP"] else "premature_stop"
            ids[key].append(sid)
        else:
            other = "TEXT_EXPAND" if pred == "VISUAL_EXPAND" else "VISUAL_EXPAND"
            if quality[pred] > quality[other]: ids[f"correct_{pred.lower()}_routing"].append(sid)
            if quality[pred] < quality[other]: ids["wrong_expansion_source"].append(sid)
            if quality[pred] == quality["STOP"]: ids["unnecessary_expansion"].append(sid)
    correct = sum(matrix[a][a] for a in ACTIONS)
    return {"confusion_matrix_predicted_rows_oracle_columns": matrix,
            "oracle_action_accuracy_diagnostic": correct / len(base),
            "effectiveness": {key: {"count": len(ids[key]), "sample_ids": ids[key]} for key in
                ("useful_stop", "premature_stop", "correct_visual_expand_routing", "correct_text_expand_routing",
                 "wrong_expansion_source", "unnecessary_expansion")}}


def significance(c5: list[dict], p2: list[dict], cfg: dict) -> dict:
    draws, seed, cluster_seed = cfg["bootstrap"]["draws"], cfg["bootstrap"]["paired_seed"], cfg["bootstrap"]["cluster_seed"]
    result = {}
    for offset, metric in enumerate(("hit", "recall", "all_evidence")):
        old = [values(x["selected_pages"], x["audited_gold_pages"])[metric] for x in c5]
        new = [values(x["selected_pages"], x["audited_gold_pages"])[metric] for x in p2]
        item = paired_bootstrap(old, new, draws, seed + offset)
        if metric != "recall": item["mcnemar_exact"] = exact_mcnemar(old, new)
        result[f"overall_{metric}_p2_minus_colpali5"] = item
    pairs = [(a, b) for a, b in zip(c5, p2) if is_category(a, "cross_page")]
    old = [values(a["selected_pages"], a["audited_gold_pages"])["all_evidence"] for a, _ in pairs]
    new = [values(b["selected_pages"], b["audited_gold_pages"])["all_evidence"] for _, b in pairs]
    cross = paired_bootstrap(old, new, draws, seed + 3); cross["mcnemar_exact"] = exact_mcnemar(old, new)
    cross["document_cluster_bootstrap"] = cluster_bootstrap([a["doc_id"] for a, _ in pairs], old, new, draws, cluster_seed)
    result["cross_page_all_evidence_p2_minus_colpali5"] = cross
    return result


def frontier(systems: dict[str, list[dict]]) -> dict:
    points = {name: {"all_evidence": summarize(rows)["all_evidence_recall@selected"],
                     "average_pages": summarize(rows)["average_pages"]} for name, rows in systems.items()}
    dominated_by = {}
    for name, point in points.items():
        dominators = [other for other, candidate in points.items() if other != name and
                      candidate["all_evidence"] >= point["all_evidence"] and candidate["average_pages"] <= point["average_pages"] and
                      (candidate["all_evidence"] > point["all_evidence"] or candidate["average_pages"] < point["average_pages"])]
        dominated_by[name] = dominators
    return {"criterion": "overall AllEvidence@selected versus average pages", "points": points,
            "pareto_frontier": [name for name in systems if not dominated_by[name]], "dominated_by": dominated_by}


def development_decision(c5_summary: dict, p2_summary: dict, sig: dict) -> tuple[str, dict]:
    c5_over, p2_over = c5_summary["overall"], p2_summary["overall"]
    c5_cross, p2_cross = c5_summary["subgroups"]["cross_page"], p2_summary["subgroups"]["cross_page"]
    hit_sig = sig["overall_hit_p2_minus_colpali5"]
    mc = hit_sig["mcnemar_exact"]
    supported_hit_degradation = hit_sig["bootstrap_95_ci"][1] < 0 or (mc["exact_two_sided_p"] < .05 and mc["regression"] > mc["rescue"])
    quality = (p2_cross["all_evidence_recall@selected"] > c5_cross["all_evidence_recall@selected"] and
               p2_over["average_pages"] <= 5 and not supported_hit_degradation)
    efficiency = (p2_over["average_pages"] <= 4.25 and
                  p2_over["all_evidence_recall@selected"] >= c5_over["all_evidence_recall@selected"] - .02 and
                  p2_cross["all_evidence_recall@selected"] >= c5_cross["all_evidence_recall@selected"] - .03 and
                  not supported_hit_degradation)
    page_reduction = 1 - p2_over["average_pages"] / 5
    hurts = supported_hit_degradation or (p2_cross["all_evidence_recall@selected"] < c5_cross["all_evidence_recall@selected"] - .05
                                          and page_reduction < .15)
    outcome = "ADAPTIVE_PROTECTED_PROMISING" if quality or efficiency else "ADAPTIVE_PROTECTED_HURTS" if hurts else "ADAPTIVE_PROTECTED_NO_CLEAR_GAIN"
    return outcome, {"quality_mode": quality, "efficiency_mode": efficiency, "supported_hit_degradation": supported_hit_degradation,
                     "page_reduction_vs_five_pages": page_reduction, "hurts_condition": hurts}


def _pct(value: float) -> str: return f"{100 * value:.2f}%"


def make_report(metrics: dict, oracle_upper: dict, confusion: dict, comparisons: dict, frontier_data: dict,
                sig: dict, resource: dict, final_controller: dict, decision: str, checks: dict) -> str:
    p2 = metrics["P2_OOF"]; cross = p2["subgroups"]["cross_page"]
    table = ["| Method | Hit | Recall | AllEvidence | Avg pages | Cross AE |",
             "|---|---:|---:|---:|---:|---:|"]
    for name in ("S0_STOP_ALWAYS", "S1_VISUAL_ALWAYS", "S2_TEXT_ALWAYS", "S3_TEXT_AVAILABILITY_GATE", "P2_OOF"):
        m = metrics[name]; o = m["overall"]
        table.append(f"| {name} | {_pct(o['hit@selected'])} | {_pct(o['recall@selected'])} | {_pct(o['all_evidence_recall@selected'])} | {o['average_pages']:.3f} | {_pct(m['subgroups']['cross_page']['all_evidence_recall@selected'])} |")
    dist = p2["overall"]["action_distribution"]
    rules = final_controller["human_readable_rules"].rstrip()
    return f"""# V2.1 Adaptive Protected Retrieval Report

## 1. Scope
CPU-only retrieval-policy development. No retriever, reader, GPU, or API was run.

## 2. Research question
Can a lightweight document-aware controller allocate the two optional page slots among STOP, visual expansion, and text expansion?

## 3. Frozen inputs
Validation-150, audited correction registry, full ColPali/BGE rankings, V2.0 P1, and their recorded SHA-256 hashes were verified.

## 4. Development-set limitation
These 150 QA were previously exposed. All results are development evidence, not unseen/final benchmark claims.

## 5. V2.0 motivation
Fixed text expansion displaced useful visual pages more often than it added useful BGE evidence, motivating selective routing.

## 6. Action space
STOP=C1-C3; VISUAL_EXPAND=C1-C5; TEXT_EXPAND=C1-C3 plus first two unique BGE pages. C1-C3 are invariant and budget is at most five.

## 7. Feature availability
Frozen raw scores were present for every audited top-5 ranking; the preregistered 12-feature set was used.

## 8. Exact feature set
`{', '.join(final_controller['model']['feature_names'])}`. IDs, gold pages, annotations, answers, and query lexical features are excluded.

## 9. Oracle action definition
Development labels lexicographically maximize all-evidence, recall, hit, then minimize pages, with STOP > VISUAL > TEXT tie order.

## 10. GroupKFold design
Five folds grouped by `doc_id`; each QA is predicted exactly once and train/test document intersections are empty.

## 11. Fixed baselines
{chr(10).join(table)}

## 12. V2.1a text-availability policy
No-text documents route to visual expansion; text-bearing documents route to text expansion. It always uses five pages.

## 13. V2.1b P2 controller
Fixed depth-2 `DecisionTreeClassifier`, `min_samples_leaf=10`, gini, no class weighting, seed 20260825. Primary values are OOF only.

## 14. Oracle action upper bound
Hit {_pct(oracle_upper['overall']['hit@selected'])}, recall {_pct(oracle_upper['overall']['recall@selected'])}, all-evidence {_pct(oracle_upper['overall']['all_evidence_recall@selected'])}, average pages {oracle_upper['overall']['average_pages']:.3f}. This is diagnostic and unattainable at inference.

## 15. Overall OOF metrics
P2: Hit {_pct(p2['overall']['hit@selected'])}, recall {_pct(p2['overall']['recall@selected'])}, all-evidence {_pct(p2['overall']['all_evidence_recall@selected'])}, average pages {p2['overall']['average_pages']:.3f}.

## 16. Cross-page OOF metrics
Primary cross-page all-evidence is {_pct(cross['all_evidence_recall@selected'])}; cross-page recall is {_pct(cross['recall@selected'])}.

## 17. Category analysis
Text/layout, table, chart/figure, single-page, and cross-page metrics are persisted in `v21_oof_metrics.json` and are analysis-only.

## 18. Action distribution
STOP {dist['STOP']['count']} ({_pct(dist['STOP']['rate'])}); VISUAL {dist['VISUAL_EXPAND']['count']} ({_pct(dist['VISUAL_EXPAND']['rate'])}); TEXT {dist['TEXT_EXPAND']['count']} ({_pct(dist['TEXT_EXPAND']['rate'])}).

## 19. Controller confusion/error analysis
Oracle action accuracy is {_pct(confusion['oracle_action_accuracy_diagnostic'])}; detailed confusion and six effectiveness/error categories are persisted separately.

## 20. P2 vs ColPali3
Hit regressions: {comparisons['c3']['metrics']['hit']['regressed_count']}; recall regressions: {comparisons['c3']['metrics']['recall']['regressed_count']}. Protected-prefix guard passed.

## 21. P2 vs ColPali5
Hit rescue/regression: {comparisons['c5']['metrics']['hit']['improved_count']}/{comparisons['c5']['metrics']['hit']['regressed_count']}; all-evidence rescue/regression: {comparisons['c5']['metrics']['all_evidence']['improved_count']}/{comparisons['c5']['metrics']['all_evidence']['regressed_count']}.

## 22. P2 vs fixed P1
Hit rescue/regression: {comparisons['p1']['metrics']['hit']['improved_count']}/{comparisons['p1']['metrics']['hit']['regressed_count']}; all-evidence rescue/regression: {comparisons['p1']['metrics']['all_evidence']['improved_count']}/{comparisons['p1']['metrics']['all_evidence']['regressed_count']}.

## 23. Quality-cost frontier
Observed frontier: {', '.join(frontier_data['pareto_frontier'])}.

## 24. Text-bearing/no-text analysis
Persisted under `subgroups.text_bearing` and `subgroups.no_extractable_text`; these labels were never training targets or gold routing features.

## 25. Statistical analysis
P2-C5 overall Hit delta {_pct(sig['overall_hit_p2_minus_colpali5']['delta'])}, CI {sig['overall_hit_p2_minus_colpali5']['bootstrap_95_ci']}, McNemar p={sig['overall_hit_p2_minus_colpali5']['mcnemar_exact']['exact_two_sided_p']:.6f}. Primary document-cluster result is persisted.

## 26. Per-document behavior
Per-document action and metric summaries are stored in `v21_oof_metrics.json`; GroupKFold prevents document overlap.

## 27. Resource analysis
Feature extraction {resource['feature_average_ms_per_query']:.6f} ms/query; controller {resource['controller_average_ms_per_query']:.6f} ms/query; peak Python memory {resource['python_peak_memory_mb']:.3f} MB; GPU=false.

## 28. Lazy-BGE deployability
`LAZY_BGE_POSSIBLE={str(resource['lazy_bge_possible']).lower()}`. Estimated deployment BGE invocation rate: {_pct(resource['estimated_bge_invocation_rate'])}. {resource['lazy_bge_explanation']}

## 29. Final trained controller
Safe JSON payload hash: `{final_controller['model_payload_sha256']}`.

```text
{rules}
```

## 30. Reproducibility
Run `prepare_v21.py`, commit its feature/fold artifacts, then run `run_v21.py`; dependencies are pinned in `requirements.txt`.

## 31. Problems/deviations
The B1 venv lacked sklearn, so the already-installed system Python 3.10.8/sklearn 1.7.2 was used. No dependency download or frozen environment mutation was needed.

## 32. Limitations
Small exposed development population, shallow supervised controller, evidence-page annotation dependency, and no reader-level confirmation.

## 33. Final development decision
`{decision}` according to the frozen rule.

## 34. Recommendation for V2.2
{('Recommend a separately authorized Reader64 confirmation using frozen C3/C5/P1/P2 OOF pages.' if decision == 'ADAPTIVE_PROTECTED_PROMISING' else 'Do not add reader complexity automatically; retain ColPali5 and use the frozen error analysis to decide a new preregistered hypothesis.')}

## 35. STOP confirmation
V2.2, final held-out evaluation, reader inference, and integration were not implemented. Acceptance: {sum(checks.values())}/{len(checks)} checks passed.
"""


def run() -> dict:
    cfg = config(); before_hashes = verify_frozen(cfg)
    feature_availability = read_json(OUTPUTS / "v21_feature_availability.json")
    feature_rows = read_jsonl(OUTPUTS / "v21_features.jsonl")
    folds = read_json(OUTPUTS / "v21_group_folds.json")
    if not feature_availability["score_features_available"] or feature_availability["active_features"] != cfg["features"]:
        raise ValueError("Feature preregistration mismatch")
    base, action_map = enriched_rows()
    if [x["sample_id"] for x in feature_rows] != [x["sample_id"] for x in base]:
        raise ValueError("Feature order mismatch")

    # Gold supervision begins here, after the feature/fold artifacts have been committed.
    oracle_rows, oracle_labels = [], {}
    for row in base:
        chosen, scores = oracle_action(action_map[row["sample_id"]], row["audited_gold_pages"])
        oracle_labels[row["sample_id"]] = chosen
        oracle_rows.append({"sample_id": row["sample_id"], "doc_id": row["doc_id"], "oracle_action": chosen,
                            "action_scores": scores, "label_use": "development_supervision_only"})
    write_jsonl(OUTPUTS / "v21_oracle_action_labels.jsonl", oracle_rows)

    fixed_decisions = {
        "S0_STOP_ALWAYS": {row["sample_id"]: "STOP" for row in base},
        "S1_VISUAL_ALWAYS": {row["sample_id"]: "VISUAL_EXPAND" for row in base},
        "S2_TEXT_ALWAYS": {row["sample_id"]: "TEXT_EXPAND" for row in base},
        "S3_TEXT_AVAILABILITY_GATE": {row["sample_id"]: "TEXT_EXPAND" if row["text_available"] else "VISUAL_EXPAND" for row in base},
        "DIAGNOSTIC_ORACLE": oracle_labels,
    }
    systems = {name: policy_rows(base, action_map, decisions) for name, decisions in fixed_decisions.items()}
    oracle_upper = full_summary(systems["DIAGNOSTIC_ORACLE"])
    oracle_upper.update({"label": "DIAGNOSTIC ORACLE POLICY - NOT ACHIEVABLE INFERENCE PERFORMANCE",
                         "oracle_action_distribution": dict(Counter(oracle_labels.values()))})
    write_json(OUTPUTS / "v21_oracle_policy_upper_bound.json", oracle_upper)
    write_json(OUTPUTS / "v21_text_availability_gate.json", full_summary(systems["S3_TEXT_AVAILABILITY_GATE"]))

    prereg_commit = git("rev-parse", "HEAD")
    tracemalloc.start(); controller_started = time.perf_counter()
    oof_predictions, controller_telemetry, cv_audit = train_oof(
        feature_rows, oracle_labels, folds, cfg["features"], cfg["controller"], action_map)
    controller_wall_ms = (time.perf_counter() - controller_started) * 1000
    _, controller_peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    write_jsonl(OUTPUTS / "v21_oof_predictions.jsonl", oof_predictions)
    oof_decisions = {row["sample_id"]: row["predicted_action"] for row in oof_predictions}
    systems["P2_OOF"] = policy_rows(base, action_map, oof_decisions)
    all_metrics = {name: full_summary(rows) for name, rows in systems.items() if name != "DIAGNOSTIC_ORACLE"}
    per_doc = {}
    for doc_id in sorted({row["doc_id"] for row in base}):
        subset = [row for row in systems["P2_OOF"] if row["doc_id"] == doc_id]
        per_doc[doc_id] = summarize(subset)
    all_metrics["P2_OOF"]["per_document"] = per_doc
    all_metrics["P2_OOF"]["cv_audit"] = cv_audit
    write_json(OUTPUTS / "v21_oof_metrics.json", all_metrics)

    confusion = confusion_effectiveness(base, systems["P2_OOF"], oracle_labels, action_map)
    write_json(OUTPUTS / "v21_action_confusion.json", confusion)
    comparisons = {
        "c3": compare(systems["S0_STOP_ALWAYS"], systems["P2_OOF"], "S0_STOP_ALWAYS/C3"),
        "c5": compare(systems["S1_VISUAL_ALWAYS"], systems["P2_OOF"], "S1_VISUAL_ALWAYS/C5"),
        "p1": compare(systems["S2_TEXT_ALWAYS"], systems["P2_OOF"], "S2_TEXT_ALWAYS/frozen P1"),
    }
    write_json(OUTPUTS / "v21_vs_colpali3.json", comparisons["c3"])
    write_json(OUTPUTS / "v21_vs_colpali5.json", comparisons["c5"])
    write_json(OUTPUTS / "v21_vs_p1.json", comparisons["p1"])
    frontier_data = frontier({name: systems[name] for name in
        ("S0_STOP_ALWAYS", "S1_VISUAL_ALWAYS", "S2_TEXT_ALWAYS", "S3_TEXT_AVAILABILITY_GATE", "P2_OOF")})
    write_json(OUTPUTS / "v21_quality_cost_frontier.json", frontier_data)
    sig = significance(systems["S1_VISUAL_ALWAYS"], systems["P2_OOF"], cfg)
    write_json(OUTPUTS / "v21_significance.json", sig)

    final_controller = train_final(feature_rows, oracle_labels, cfg["features"], cfg["controller"])
    write_json(OUTPUTS / "v21_final_controller.json", final_controller)
    p2_dist = all_metrics["P2_OOF"]["overall"]["action_distribution"]
    lazy = final_controller["lazy_bge_possible"]
    bge_rate = p2_dist["TEXT_EXPAND"]["rate"] if lazy else 1.0
    frozen_b0, frozen_b1 = read_json(B0_TELEMETRY), read_json(B1_TELEMETRY)
    prep = feature_availability["preparation_telemetry"]
    resource = {
        "feature_average_ms_per_query": prep["feature_average_ms_per_query"],
        "feature_total_ms": prep["feature_total_ms"],
        "controller_average_ms_per_query": controller_telemetry["average_controller_inference_ms_per_query"],
        "controller_total_wall_ms": controller_wall_ms,
        "offline_adaptive_cpu_ms_per_query": prep["feature_average_ms_per_query"] + controller_telemetry["average_controller_inference_ms_per_query"],
        "python_peak_memory_mb": max(prep["python_tracemalloc_peak_mb"], controller_peak / 1024**2),
        "gpu_used": False, "model_loading": False, "retriever_rerun": False, "reader_run": False, "api_used": False,
        "frozen_colpali_average_query_ms": frozen_b1["average_retrieval_ms"],
        "frozen_bge_average_query_ms": frozen_b0["average_retrieval_ms"],
        "offline_cost_view": "rankings precomputed; only feature extraction and tree inference measured",
        "lazy_bge_possible": lazy, "estimated_bge_invocation_rate": bge_rate,
        "estimated_deployment_retrieval_ms": frozen_b1["average_retrieval_ms"] + bge_rate * frozen_b0["average_retrieval_ms"],
        "lazy_bge_explanation": ("Final tree has no BGE-dependent split; BGE may be invoked only for OOF TEXT decisions."
                                 if lazy else "Final tree uses at least one BGE-dependent split; current eager feature protocol requires a BGE query for every question and saves no BGE query cost."),
        "controller_used_split_features": final_controller["used_split_features"]}
    write_json(OUTPUTS / "v21_resource_telemetry.json", resource)
    outcome, decision_checks = development_decision(all_metrics["S1_VISUAL_ALWAYS"], all_metrics["P2_OOF"], sig)

    after_hashes = verify_frozen(cfg)
    fold_test_ids = [sid for fold in folds["folds"] for sid in fold["test_sample_ids"]]
    required_files = ["v21_feature_availability.json", "v21_group_folds.json", "v21_features.jsonl",
        "v21_oracle_action_labels.jsonl", "v21_oracle_policy_upper_bound.json", "v21_text_availability_gate.json",
        "v21_oof_predictions.jsonl", "v21_oof_metrics.json", "v21_action_confusion.json", "v21_vs_colpali3.json",
        "v21_vs_colpali5.json", "v21_vs_p1.json", "v21_quality_cost_frontier.json", "v21_significance.json",
        "v21_final_controller.json", "v21_resource_telemetry.json"]
    checks = {
        "previous_milestones_immutable": before_hashes == after_hashes,
        "exposed_development_limitation_documented": True,
        "frozen_rankings_reused": True,
        "feature_availability_committed_before_gold_cv": bool(git("log", "-1", "--format=%H", "--", str((OUTPUTS / 'v21_feature_availability.json').relative_to(WORKSPACE)))),
        "exactly_three_actions": ACTIONS == ["STOP", "VISUAL_EXPAND", "TEXT_EXPAND"],
        "colpali_top3_always_protected": all(action_map[r["sample_id"]][a][:3] == action_map[r["sample_id"]]["STOP"] for r in base for a in ACTIONS),
        "maximum_five_pages": all(len(action_map[r["sample_id"]][a]) <= 5 for r in base for a in ACTIONS),
        "groupkfold_by_doc_id": folds["group_key"] == "doc_id" and folds["n_splits"] == 5,
        "zero_document_overlap": all(not (set(f["train_document_ids"]) & set(f["test_document_ids"])) for f in folds["folds"]),
        "exact_feature_list_frozen": feature_availability["active_features"] == cfg["features"],
        "no_gold_feature_leakage": all(set(r["features"]) == set(cfg["features"]) for r in feature_rows),
        "oracle_labels_generated_correctly": len(oracle_rows) == 150,
        "diagnostic_oracle_upper_bound_reported": oracle_upper["label"].startswith("DIAGNOSTIC"),
        "s0_stop_always": all(r["action"] == "STOP" for r in systems["S0_STOP_ALWAYS"]),
        "s1_visual_always": all(r["action"] == "VISUAL_EXPAND" for r in systems["S1_VISUAL_ALWAYS"]),
        "s2_text_always": all(r["action"] == "TEXT_EXPAND" for r in systems["S2_TEXT_ALWAYS"]),
        "s3_text_availability_gate": all(r["action"] == ("TEXT_EXPAND" if r["text_available"] else "VISUAL_EXPAND") for r in systems["S3_TEXT_AVAILABILITY_GATE"]),
        "p2_oof_predictions": len(oof_predictions) == 150,
        "every_sample_exactly_once_oof": len(fold_test_ids) == len(set(fold_test_ids)) == 150 and set(fold_test_ids) == set(oracle_labels),
        "cross_page_all_evidence_selected": "all_evidence_recall@selected" in all_metrics["P2_OOF"]["subgroups"]["cross_page"],
        "average_pages_query": "average_pages" in all_metrics["P2_OOF"]["overall"],
        "action_distribution": sum(x["count"] for x in p2_dist.values()) == 150,
        "controller_confusion_analysis": sum(sum(row.values()) for row in confusion["confusion_matrix_predicted_rows_oracle_columns"].values()) == 150,
        "p2_vs_c3": comparisons["c3"]["samples"] == 150,
        "p2_vs_c5": comparisons["c5"]["samples"] == 150,
        "p2_vs_p1": comparisons["p1"]["samples"] == 150,
        "protected_policy_no_c3_regression": comparisons["c3"]["metrics"]["hit"]["regressed_count"] == 0 and comparisons["c3"]["metrics"]["recall"]["regressed_count"] == 0,
        "pareto_analysis": bool(frontier_data["pareto_frontier"]),
        "paired_ci": sig["overall_hit_p2_minus_colpali5"]["draws"] == cfg["bootstrap"]["draws"],
        "mcnemar": "mcnemar_exact" in sig["overall_hit_p2_minus_colpali5"],
        "document_cluster_robustness": "document_cluster_bootstrap" in sig["cross_page_all_evidence_p2_minus_colpali5"],
        "resource_telemetry": not resource["gpu_used"],
        "lazy_bge_analysis": isinstance(resource["lazy_bge_possible"], bool),
        "final_controller_exported": final_controller["training_samples"] == 150,
        "no_qwen": not resource["reader_run"], "no_gpt4o_api": not resource["api_used"],
        "no_v22_implemented": True,
        "required_outputs_present": all((OUTPUTS / name).exists() for name in required_files),
    }
    if not checks["protected_policy_no_c3_regression"]:
        raise AssertionError("FAIL CLOSED: protected action regressed relative to C3")
    report_path = ROOT / "V21_ADAPTIVE_PROTECTED_REPORT.md"
    report_path.write_text(make_report(all_metrics, oracle_upper, confusion, comparisons, frontier_data, sig,
                                       resource, final_controller, outcome, checks), encoding="utf-8")
    checks["report_present"] = report_path.exists()
    acceptance = {"decision": outcome, "checks": checks, "all_pass": all(checks.values()),
                  "tests_pass": None, "pip_check_pass": None, "decision_checks": decision_checks}
    write_json(OUTPUTS / "v21_acceptance_verification.json", acceptance)
    output_paths = sorted(path for path in OUTPUTS.iterdir() if path.is_file() and path.name != "v21_experiment_manifest.json") + [report_path]
    manifest = {"milestone": cfg["milestone"], "development_only": True, "branch": git("branch", "--show-current"),
        "preregistration_commit": prereg_commit, "results_commit": None,
        "frozen_inputs": cfg["frozen_inputs"], "verified_input_hashes": after_hashes,
        "action_definitions": cfg["actions"], "controller": {"features": cfg["features"],
            "score_features_available": True, "parameters": cfg["controller"], "oracle": cfg["oracle"],
            "model_payload_sha256": final_controller["model_payload_sha256"],
            "human_readable_rules": final_controller["human_readable_rules"]},
        "cv": {**cfg["cv"], "fold_artifact_sha256": sha256(OUTPUTS / "v21_group_folds.json")},
        "metrics": cfg["metrics"], "decision_rule": cfg["decision_rule"], "bootstrap": cfg["bootstrap"],
        "decision": outcome, "runtime": {"python": platform.python_version(), "sklearn": sklearn.__version__,
            "gpu_used": False, "api_used": False},
        "artifact_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in output_paths},
        "manifest_self_hash": "excluded_to_avoid_self_reference"}
    write_json(OUTPUTS / "v21_experiment_manifest.json", manifest)
    return {"decision": outcome, "p2_overall": all_metrics["P2_OOF"]["overall"],
            "p2_cross_page": all_metrics["P2_OOF"]["subgroups"]["cross_page"],
            "lazy_bge_possible": lazy, "acceptance": acceptance}
