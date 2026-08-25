from __future__ import annotations

import json
import platform
import statistics
import subprocess
import time
import tracemalloc
from collections import defaultdict

from .config import (B0_QUERY_TELEMETRY, B1_QUERY_TELEMETRY, BGE_RANKINGS, COLPALI_RANKINGS, CONFIG_PATH, OUTPUTS,
                     POPULATION, REGISTRY, ROOT, TEXT_DIAGNOSTIC, V11_MANIFEST,
                     WORKSPACE, config)
from .io_utils import read_json, read_jsonl, sha256, write_json, write_jsonl
from .metrics import category, metric_set, metrics_with_categories, sample_value
from .protected import build_full_items, construct_protected, page_order, validate_full_ranking
from .statistics import cluster_bootstrap, exact_mcnemar, paired_bootstrap, transition_details


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_inputs(cfg: dict) -> dict:
    frozen = cfg["frozen_inputs"]
    actual = {
        "validation_population_sha256": sha256(POPULATION),
        "correction_registry_sha256": sha256(REGISTRY),
        "v11_v12_manifest_sha256": sha256(V11_MANIFEST),
        "bge_full_ranking_sha256": sha256(BGE_RANKINGS),
        "colpali_full_ranking_sha256": sha256(COLPALI_RANKINGS),
        "text_availability_diagnostic_sha256": sha256(TEXT_DIAGNOSTIC),
    }
    for key, value in actual.items():
        if value != frozen[key]:
            raise ValueError(f"Frozen input hash mismatch: {key}")
    return actual


def aligned_inputs() -> tuple[list[dict], list[dict], list[dict]]:
    population, bge, colpali = read_json(POPULATION), read_jsonl(BGE_RANKINGS), read_jsonl(COLPALI_RANKINGS)
    expected = [row["sample_id"] for row in population]
    if len(expected) != 150 or [row["sample_id"] for row in bge] != expected or [row["sample_id"] for row in colpali] != expected:
        raise ValueError("Frozen population/ranking order mismatch")
    gold = {row["sample_id"]: row["audited_evidence_pages"] for row in population}
    for left, right in zip(bge, colpali):
        validate_full_ranking(left); validate_full_ranking(right)
        if (left["sample_id"], left["doc_id"], left["page_count"]) != (right["sample_id"], right["doc_id"], right["page_count"]):
            raise ValueError("BGE/ColPali row mismatch")
        if left["audited_gold_pages"] != right["audited_gold_pages"] or left["audited_gold_pages"] != gold[left["sample_id"]]:
            raise ValueError("Audited gold mismatch")
    return population, bge, colpali


def construct_rows(bge: list[dict], colpali: list[dict], cfg: dict) -> tuple[list[dict], dict]:
    no_text = set(read_json(TEXT_DIAGNOSTIC)["groups"]["no_extractable_text"]["doc_ids"])
    started = time.perf_counter(); tracemalloc.start(); rows, per_query = [], []
    for left, right in zip(bge, colpali):
        query_started = time.perf_counter()
        b_pages, c_pages = page_order(left), page_order(right)
        result = construct_protected(c_pages, b_pages, right["page_count"],
                                     cfg["algorithm"]["protected_k"], cfg["algorithm"]["total_budget"])
        full_items = build_full_items(result, c_pages, b_pages)
        elapsed = (time.perf_counter() - query_started) * 1000; per_query.append(elapsed)
        c_rank = {page: rank for rank, page in enumerate(c_pages, 1)}
        b_rank = {page: rank for rank, page in enumerate(b_pages, 1)}
        rows.append({
            "sample_id": right["sample_id"], "doc_id": right["doc_id"], "question": right["question"],
            "audited_gold_pages": right["audited_gold_pages"], "raw_gold_pages": right["raw_gold_pages"],
            "evidence_sources": right["evidence_sources"], "page_count": right["page_count"],
            "colpali_top5": c_pages[:5], "bge_top5": b_pages[:5],
            "protected_top3": result["protected_top3"], "bge_added_pages": result["bge_added_pages"],
            "bge_added_page_ranks": [{"page_idx": page, "bge_rank": b_rank[page], "colpali_rank": c_rank[page]}
                                      for page in result["bge_added_pages"]],
            "fallback_pages": result["fallback_pages"], "p1_top5": result["p1_top5"],
            "full_p1_ranking": full_items, "text_available": right["doc_id"] not in no_text,
            "construction_ms": round(elapsed, 6),
        })
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    telemetry = {"ranking_load_excluded_from_construction": True, "queries": len(rows),
                 "total_construction_ms": (time.perf_counter() - started) * 1000,
                 "average_construction_ms": statistics.fmean(per_query), "max_construction_ms": max(per_query),
                 "python_tracemalloc_peak_mb": peak / 1024**2, "gpu_used": False,
                 "model_loading": False, "retriever_rerun": False}
    return rows, telemetry


def views(colpali: list[dict], protected: list[dict]) -> dict[str, list[dict]]:
    c3, c5, p1 = [], [], []
    for source, candidate in zip(colpali, protected):
        common = {"sample_id": source["sample_id"], "doc_id": source["doc_id"], "question": source["question"],
                  "audited_gold_pages": source["audited_gold_pages"], "evidence_sources": source["evidence_sources"],
                  "colpali_top5": candidate["colpali_top5"], "bge_top5": candidate["bge_top5"]}
        c3.append({**common, "retrieved_pages": candidate["colpali_top5"][:3]})
        c5.append({**common, "retrieved_pages": candidate["colpali_top5"]})
        p1.append({**common, "retrieved_pages": candidate["p1_top5"]})
    return {"b1_colpali_c3": c3, "b1_colpali_c5": c5, "p1_colpali3_bge2": p1}


def paired_result(old: list[dict], new: list[dict], metric: str, k: int, draws: int, seed: int,
                  include_mcnemar: bool = True) -> dict:
    before = [sample_value(row, metric, k) for row in old]
    after = [sample_value(row, metric, k) for row in new]
    result = paired_bootstrap(before, after, draws, seed)
    if include_mcnemar:
        result.update(exact_mcnemar(before, after))
    return result


def mechanism(rows: list[dict]) -> dict:
    records = []; counts = defaultdict(int)
    for row in rows:
        gold, protected = set(row["audited_gold_pages"]), set(row["protected_top3"])
        useful = sorted((set(row["bge_added_pages"]) & gold) - protected)
        displaced = sorted((set(row["colpali_top5"][3:5]) & gold) - set(row["p1_top5"]))
        label = "both" if useful and displaced else "useful_bge_only" if useful else "displaced_colpali_only" if displaced else "neither"
        counts[label] += 1
        records.append({"sample_id": row["sample_id"], "doc_id": row["doc_id"], "question": row["question"],
                        "gold_pages": row["audited_gold_pages"], "colpali_top5": row["colpali_top5"],
                        "p1_top5": row["p1_top5"], "bge_added_pages": row["bge_added_pages"],
                        "useful_bge_additions": useful, "displaced_useful_colpali_pages": displaced,
                        "condition": label, "evidence_page_delta":
                        len(gold & set(row["p1_top5"])) - len(gold & set(row["colpali_top5"]))})
    return {"counts": {key: counts[key] for key in ("useful_bge_only", "displaced_colpali_only", "both", "neither")},
            "questions_with_useful_bge": sum(bool(row["useful_bge_additions"]) for row in records),
            "questions_with_displaced_useful_colpali": sum(bool(row["displaced_useful_colpali_pages"]) for row in records),
            "total_evidence_page_delta": sum(row["evidence_page_delta"] for row in records), "records": records}


def document_distribution(primary_transition: dict, population_rows: list[dict]) -> dict:
    per_doc = defaultdict(lambda: {"rescue_count": 0, "regression_count": 0, "rescue_sample_ids": [], "regression_sample_ids": []})
    for row in population_rows:
        per_doc[row["doc_id"]]
    for key, count_key, ids_key in (("rescues", "rescue_count", "rescue_sample_ids"),
                                    ("regressions", "regression_count", "regression_sample_ids")):
        for row in primary_transition[key]:
            per_doc[row["doc_id"]][count_key] += 1; per_doc[row["doc_id"]][ids_key].append(row["sample_id"])
    records = [{"doc_id": doc, **values, "net": values["rescue_count"] - values["regression_count"]}
               for doc, values in sorted(per_doc.items())]
    rescue_docs = [row["doc_id"] for row in records if row["rescue_count"]]
    regression_docs = [row["doc_id"] for row in records if row["regression_count"]]
    return {"rescue_document_count": len(rescue_docs), "regression_document_count": len(regression_docs),
            "rescue_doc_ids": rescue_docs, "regression_doc_ids": regression_docs,
            "max_rescues_from_one_document": max((row["rescue_count"] for row in records), default=0),
            "max_regressions_from_one_document": max((row["regression_count"] for row in records), default=0),
            "documents": records}


def decision(primary: dict, overall_hit: dict, distribution: dict) -> tuple[str, dict]:
    supported_hit_degradation = (overall_hit["bootstrap_95_ci"][1] < 0 or
        (overall_hit["exact_two_sided_p"] < .05 and overall_hit["regression"] > overall_hit["rescue"]))
    improves = (primary["delta"] > 0 and primary["rescue"] > primary["regression"] and
                distribution["rescue_document_count"] >= 2 and not supported_hit_degradation)
    hurts = ((primary["delta"] < 0 and primary["regression"] > primary["rescue"]) or supported_hit_degradation)
    outcome = "PROTECTED_FIXED_IMPROVES" if improves else "PROTECTED_FIXED_HURTS" if hurts else "PROTECTED_FIXED_NO_CLEAR_GAIN"
    return outcome, {"primary_delta_gt_zero": primary["delta"] > 0,
                     "primary_rescues_gt_regressions": primary["rescue"] > primary["regression"],
                     "primary_rescue_documents_gte_2": distribution["rescue_document_count"] >= 2,
                     "supported_overall_hit5_degradation": supported_hit_degradation}


def percent(value: float) -> str:
    return f"{100 * value:.2f}%"


def report(metrics: dict, comparison: dict, rescue: dict, expansion: dict, mech: dict, docs: dict,
           text_diag: dict, significance: dict, telemetry: dict, outcome: str) -> str:
    c5, p1 = metrics["b1_colpali_c5"], metrics["p1_colpali3_bge2"]
    overall_c, overall_p = c5["overall"], p1["overall"]
    cross_c, cross_p = c5["categories"]["cross_page"], p1["categories"]["cross_page"]
    lines = ["# V2.0 Protected Fixed Multimodal Expansion", "", "## 1. Scope", "",
             "Retrieval-only CPU construction from frozen BGE-M3 and ColPali full rankings. No retriever, reader, OCR, API, model, or GPU was run.", "",
             "## 2. Research question", "", "At the same five-page budget, are two unique BGE pages more useful than ColPali ranks 4-5 when ColPali ranks 1-3 are protected?", "",
             "## 3. Frozen inputs", "", "Validation-150 and V1.1/V1.2 commit/tag/hashes were verified before construction. See the experiment manifest.", "",
             "## 4. Validation status / exposed-set limitation", "", "Validation-150 is an exposed development population. These results are not a final held-out benchmark claim.", "",
             "## 5. Exact P1 construction", "", "Keep ColPali C1-C3; append the first two BGE-ranked pages not already selected; then append all unused ColPali pages in original order.", "",
             "## 6. Fair baseline definition", "", "Primary comparison: B1 ColPali top-5 versus P1 ColPali3+BGE2, both with page budget 5.", "",
             "## 7. Primary metric", "", "Cross-page AllEvidenceRecall@5.", "",
             "## 8. Overall metrics", "", "| Metric | ColPali top-5 | P1 C3+B2 | Delta |", "|---|---:|---:|---:|",
             f"| Hit@5 | {percent(overall_c['hit@5'])} | {percent(overall_p['hit@5'])} | {100*(overall_p['hit@5']-overall_c['hit@5']):.2f} pp |",
             f"| Recall@5 | {percent(overall_c['recall@5'])} | {percent(overall_p['recall@5'])} | {100*(overall_p['recall@5']-overall_c['recall@5']):.2f} pp |",
             f"| AllEvidenceRecall@5 | {percent(overall_c['all_evidence_recall@5'])} | {percent(overall_p['all_evidence_recall@5'])} | {100*(overall_p['all_evidence_recall@5']-overall_c['all_evidence_recall@5']):.2f} pp |",
             f"| MRR@5 | {percent(overall_c['mrr@5'])} | {percent(overall_p['mrr@5'])} | {100*(overall_p['mrr@5']-overall_c['mrr@5']):.2f} pp |", "",
             "## 9. Cross-page results", "", "| Metric | ColPali top-5 | P1 C3+B2 | Delta |", "|---|---:|---:|---:|",
             f"| Hit@5 | {percent(cross_c['hit@5'])} | {percent(cross_p['hit@5'])} | {100*(cross_p['hit@5']-cross_c['hit@5']):.2f} pp |",
             f"| Recall@5 | {percent(cross_c['recall@5'])} | {percent(cross_p['recall@5'])} | {100*(cross_p['recall@5']-cross_c['recall@5']):.2f} pp |",
             f"| AllEvidenceRecall@5 | {percent(cross_c['all_evidence_recall@5'])} | {percent(cross_p['all_evidence_recall@5'])} | {100*(cross_p['all_evidence_recall@5']-cross_c['all_evidence_recall@5']):.2f} pp |", "",
             "## 10. Category results", "", "| Category | n | ColPali Hit/Recall/AllEvidence@5 | P1 Hit/Recall/AllEvidence@5 |", "|---|---:|---:|---:|"]
    for cat in ("single_page", "cross_page", "text_layout", "table", "chart_figure"):
        a, b = c5["categories"][cat], p1["categories"][cat]
        lines.append(f"| {cat} | {a['samples']} | {percent(a['hit@5'])} / {percent(a['recall@5'])} / {percent(a['all_evidence_recall@5'])} | {percent(b['hit@5'])} / {percent(b['recall@5'])} / {percent(b['all_evidence_recall@5'])} |")
    primary = rescue["cross_page"]["all_evidence@5"]
    lines += ["", "## 11. P1 vs ColPali5", "", f"Primary delta: {100*significance['primary_cross_page_all_evidence@5']['delta']:.2f} percentage points.", "",
              "## 12. Rescue/regression", "", f"Overall Hit@5: {rescue['overall']['hit@5']['rescue_count']} rescues, {rescue['overall']['hit@5']['regression_count']} regressions.",
              f"Overall AllEvidence@5: {rescue['overall']['all_evidence@5']['rescue_count']} rescues, {rescue['overall']['all_evidence@5']['regression_count']} regressions.",
              f"Cross-page AllEvidence@5: {primary['rescue_count']} rescues, {primary['regression_count']} regressions, net {primary['net']}.", "",
              "## 13. Top3 expansion rescue", "", f"Hit rescues: {expansion['hit@5']['rescue_count']}; complete-evidence rescues: {expansion['all_evidence@5']['rescue_count']}.", "",
              "## 14. BGE gain vs displaced visual evidence", "", f"Useful BGE additions: {mech['questions_with_useful_bge']} questions; displaced useful ColPali rank4-5 pages: {mech['questions_with_displaced_useful_colpali']} questions; total evidence-page delta: {mech['total_evidence_page_delta']}.", "",
              "## 15. Per-document gain distribution", "", f"Primary rescues span {docs['rescue_document_count']} documents; regressions span {docs['regression_document_count']} documents; maximum rescues from one document: {docs['max_rescues_from_one_document']}.", "",
              "## 16. Text-availability diagnostic", "", "Descriptive only; it does not alter P1.", ""]
    for group, values in text_diag["groups"].items():
        a, b = values["metrics"]["b1_colpali_c5"], values["metrics"]["p1_colpali3_bge2"]
        lines.append(f"- {group} ({values['samples']} QA): Hit@5 {percent(a['hit@5'])} -> {percent(b['hit@5'])}; AllEvidence@5 {percent(a['all_evidence_recall@5'])} -> {percent(b['all_evidence_recall@5'])}.")
    sig = significance["primary_cross_page_all_evidence@5"]
    lines += ["", "## 17. Statistical analysis", "", f"Primary paired-bootstrap 95% CI: [{percent(sig['bootstrap_95_ci'][0])}, {percent(sig['bootstrap_95_ci'][1])}]; exact McNemar p={sig['exact_two_sided_p']:.6f}. Document-cluster bootstrap is reported as robustness analysis.", "",
              "## 18. Resource cost", "", f"Load time {telemetry['ranking_load_ms']:.2f} ms; construction average {telemetry['average_construction_ms']:.6f} ms/query; total {telemetry['total_construction_ms']:.2f} ms; Python peak {telemetry['python_tracemalloc_peak_mb']:.2f} MB; GPU used: false. Deployment still requires both frozen retrievers.", "",
              "## 19. Reproducibility", "", "Commands and pinned configuration are in README.md and preregistered_config.json.", "",
              "## 20. Problems/deviations", "", "No algorithmic or statistical deviation. After results, reporting-only completeness was expanded to retain zero-transition documents and cite frozen query telemetry; metrics and decision were unchanged. Deterministic fallback was implemented but not triggered because validation documents exceed five pages.", "",
              "## 21. Limitations", "", "Development-set result only; no reader ACC/F1; categories overlap; document-cluster inference is descriptive.", "",
              "## 22. Final decision", "", f"**{outcome}**", "", f"Frozen system context: BGE query average {telemetry['frozen_bge_average_query_ms']:.2f} ms; ColPali query average {telemetry['frozen_colpali_average_query_ms']:.2f} ms. These are not attributed to CPU fusion.", "",
              "## 23. Recommendation for V2.1", "", "Freeze P1 as a negative fixed-hybrid baseline. A separately preregistered V2.1 may choose among STOP at ColPali3, VISUAL_EXPAND with ColPali4-5, and TEXT_EXPAND with unique BGE pages. Text availability may be used only as a non-gold feature.", "",
              "## 24. STOP confirmation", "", "Stopped before V2.1, adaptive routing, reader inference, API evaluation, or system integration.", ""]
    return "\n".join(lines)


def run() -> dict:
    cfg = config(); before_hashes = verify_inputs(cfg)
    load_started = time.perf_counter(); population, bge, colpali = aligned_inputs()
    ranking_load_ms = (time.perf_counter() - load_started) * 1000
    protected, telemetry = construct_rows(bge, colpali, cfg); telemetry["ranking_load_ms"] = ranking_load_ms
    write_jsonl(OUTPUTS / "v20_protected_full_rankings.jsonl", protected)
    systems = views(colpali, protected)
    all_metrics = {name: metrics_with_categories(rows) for name, rows in systems.items()}
    write_json(OUTPUTS / "v20_protected_metrics.json", all_metrics)
    keys = ("hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5",
            "all_evidence_recall@3", "all_evidence_recall@5", "mrr@5")
    comparison = {"primary_fair_comparison": "b1_colpali_c5_vs_p1_colpali3_bge2", "page_budget": 5,
                  "overall": {key: {"b1_colpali_c5": all_metrics["b1_colpali_c5"]["overall"][key],
                    "p1_colpali3_bge2": all_metrics["p1_colpali3_bge2"]["overall"][key],
                    "delta": all_metrics["p1_colpali3_bge2"]["overall"][key] - all_metrics["b1_colpali_c5"]["overall"][key]} for key in keys},
                  "cross_page": {key: {"b1_colpali_c5": all_metrics["b1_colpali_c5"]["categories"]["cross_page"][key],
                    "p1_colpali3_bge2": all_metrics["p1_colpali3_bge2"]["categories"]["cross_page"][key],
                    "delta": all_metrics["p1_colpali3_bge2"]["categories"]["cross_page"][key] - all_metrics["b1_colpali_c5"]["categories"]["cross_page"][key]} for key in keys}}
    write_json(OUTPUTS / "v20_vs_colpali5.json", comparison)
    c5, p1, c3 = systems["b1_colpali_c5"], systems["p1_colpali3_bge2"], systems["b1_colpali_c3"]
    cross_pairs = [(old, new) for old, new in zip(c5, p1) if category(old, "cross_page")]
    cross_old, cross_new = [x for x, _ in cross_pairs], [y for _, y in cross_pairs]
    rescue = {"overall": {"hit@5": transition_details(c5, p1, "hit", 5),
                           "all_evidence@5": transition_details(c5, p1, "all_evidence", 5)},
              "cross_page": {"hit@5": transition_details(cross_old, cross_new, "hit", 5),
                             "all_evidence@5": transition_details(cross_old, cross_new, "all_evidence", 5)}}
    write_json(OUTPUTS / "v20_rescue_regression.json", rescue)
    expansion = {"reference": "ColPali top-3", "candidate": "P1 top-5",
                 "hit@5": transition_details(c3, p1, "hit", 5),
                 "all_evidence@5": transition_details(c3, p1, "all_evidence", 5)}
    for key in ("hit@5", "all_evidence@5"):
        for item in expansion[key]["rescues"]:
            source = next(row for row in protected if row["sample_id"] == item["sample_id"])
            item["category"] = source["evidence_sources"]
            item["single_or_cross_page"] = "single_page" if len(item["gold_pages"]) == 1 else "cross_page"
    write_json(OUTPUTS / "v20_top3_expansion_rescue.json", expansion)
    mech = mechanism(protected); write_json(OUTPUTS / "v20_slot_mechanism_analysis.json", mech)
    distribution = document_distribution(rescue["cross_page"]["all_evidence@5"], cross_old)
    write_json(OUTPUTS / "v20_document_distribution.json", distribution)
    text_diag = {"status": "preregistered_descriptive_subgroup_not_used_by_p1", "groups": {}}
    for label, predicate in (("text_bearing", lambda row: row["text_available"]),
                             ("no_extractable_text", lambda row: not row["text_available"])):
        indices = [i for i, row in enumerate(protected) if predicate(row)]
        grouped = {name: [rows[i] for i in indices] for name, rows in systems.items()}
        text_diag["groups"][label] = {"samples": len(indices), "documents": len({protected[i]["doc_id"] for i in indices}),
            "metrics": {name: metric_set(rows) for name, rows in grouped.items()},
            "hit@5_transition": transition_details(grouped["b1_colpali_c5"], grouped["p1_colpali3_bge2"], "hit", 5),
            "all_evidence@5_transition": transition_details(grouped["b1_colpali_c5"], grouped["p1_colpali3_bge2"], "all_evidence", 5)}
    write_json(OUTPUTS / "v20_text_availability_diagnostic.json", text_diag)
    draws, seed, cluster_seed = cfg["bootstrap"]["draws"], cfg["bootstrap"]["paired_seed"], cfg["bootstrap"]["document_cluster_seed"]
    significance = {
        "primary_cross_page_all_evidence@5": paired_result(cross_old, cross_new, "all_evidence", 5, draws, seed),
        "overall_hit@5": paired_result(c5, p1, "hit", 5, draws, seed + 1),
        "overall_all_evidence@5": paired_result(c5, p1, "all_evidence", 5, draws, seed + 2),
        "overall_recall@5": paired_result(c5, p1, "recall", 5, draws, seed + 3, False),
    }
    old_values = [sample_value(row, "all_evidence", 5) for row in cross_old]
    new_values = [sample_value(row, "all_evidence", 5) for row in cross_new]
    significance["primary_document_cluster_robustness"] = cluster_bootstrap(cross_old, cross_new, old_values, new_values, draws, cluster_seed)
    write_json(OUTPUTS / "v20_significance.json", significance)
    frozen_b0_telemetry, frozen_b1_telemetry = read_json(B0_QUERY_TELEMETRY), read_json(B1_QUERY_TELEMETRY)
    telemetry.update({"frozen_bge_average_query_ms": frozen_b0_telemetry["average_retrieval_ms"],
                      "frozen_colpali_average_query_ms": frozen_b1_telemetry["average_retrieval_ms"],
                      "frozen_bge_query_telemetry_sha256": sha256(B0_QUERY_TELEMETRY),
                      "frozen_colpali_query_telemetry_sha256": sha256(B1_QUERY_TELEMETRY)})
    outcome, decision_checks = decision(significance["primary_cross_page_all_evidence@5"], significance["overall_hit@5"], distribution)
    comparison["decision"] = outcome; comparison["decision_checks"] = decision_checks
    write_json(OUTPUTS / "v20_vs_colpali5.json", comparison)
    write_json(OUTPUTS / "v20_resource_telemetry.json", telemetry)
    report_path = ROOT / "V20_PROTECTED_FIXED_REPORT.md"
    report_path.write_text(report(all_metrics, comparison, rescue, expansion, mech, distribution, text_diag, significance, telemetry, outcome), encoding="utf-8")
    after_hashes = verify_inputs(cfg)
    acceptance = {"checks": {
        "previous_milestones_immutable": before_hashes == after_hashes,
        "validation_population_unchanged": after_hashes["validation_population_sha256"] == cfg["frozen_inputs"]["validation_population_sha256"],
        "audited_registry_unchanged": after_hashes["correction_registry_sha256"] == cfg["frozen_inputs"]["correction_registry_sha256"],
        "frozen_full_rankings_reused": after_hashes["bge_full_ranking_sha256"] == cfg["frozen_inputs"]["bge_full_ranking_sha256"] and after_hashes["colpali_full_ranking_sha256"] == cfg["frozen_inputs"]["colpali_full_ranking_sha256"],
        "no_retriever_rerun": not telemetry["retriever_rerun"], "no_reader_api_run": True,
        "exact_protected_rule": all(row["p1_top5"][:3] == row["colpali_top5"][:3] for row in protected),
        "colpali_top3_preserved": all(row["protected_top3"] == row["colpali_top5"][:3] for row in protected),
        "page_budget_5": all(len(row["p1_top5"]) == min(5, row["page_count"]) for row in protected),
        "full_ranking_deterministic": all(sorted(item["page_idx"] for item in row["full_p1_ranking"]) == list(range(row["page_count"])) for row in protected),
        "primary_comparison_p1_vs_colpali5": comparison["primary_fair_comparison"] == "b1_colpali_c5_vs_p1_colpali3_bge2",
        "primary_cross_page_all_evidence_reported": "primary_cross_page_all_evidence@5" in significance,
        "overall_metrics_reported": all(key in all_metrics["p1_colpali3_bge2"]["overall"] for key in ("hit@5", "recall@5", "all_evidence_recall@5")),
        "category_analysis": len(all_metrics["p1_colpali3_bge2"]["categories"]) == 5,
        "rescue_regression": "all_evidence@5" in rescue["cross_page"], "expansion_rescue": "hit@5" in expansion,
        "slot_mechanism": len(mech["records"]) == 150, "document_distribution": "documents" in distribution,
        "text_availability": sum(group["samples"] for group in text_diag["groups"].values()) == 150,
        "paired_ci": significance["primary_cross_page_all_evidence@5"]["draws"] == draws,
        "mcnemar": "exact_two_sided_p" in significance["primary_cross_page_all_evidence@5"],
        "gpu_used_false": not telemetry["gpu_used"], "report": report_path.is_file(),
    }}
    acceptance["all_pass"] = all(acceptance["checks"].values())
    write_json(OUTPUTS / "v20_acceptance_verification.json", acceptance)
    output_paths = sorted(path for path in OUTPUTS.iterdir() if path.is_file() and path.name != "v20_experiment_manifest.json") + [report_path]
    manifest = {"milestone": cfg["milestone"], "branch": git("branch", "--show-current"),
                "preregistration_implementation_commit": git("rev-parse", "HEAD"), "final_results_commit": None,
                "frozen_inputs": cfg["frozen_inputs"], "verified_input_hashes": after_hashes,
                "p1_algorithm": cfg["algorithm"], "primary_metric": cfg["primary_metric"],
                "decision_rule": cfg["decision_rule"], "bootstrap": cfg["bootstrap"],
                "runtime": {"python": platform.python_version(), "gpu_used": False, "model_loading": False},
                "decision": outcome, "artifact_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in output_paths},
                "manifest_self_hash": "excluded_to_avoid_self_reference"}
    write_json(OUTPUTS / "v20_experiment_manifest.json", manifest)
    return {"decision": outcome, "comparison": comparison, "acceptance": acceptance, "telemetry": telemetry}
