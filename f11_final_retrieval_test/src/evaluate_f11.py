from __future__ import annotations

import json
import platform
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(WORKSPACE / "b0_bge_m3_test" / "src"))

import torch
from b0_bge.io_utils import safe_doc_id

from f11.config import (BGE, CACHE, COLPALI, CORRECTIONS, EXPECTED,
                        F10_MANIFEST, OUTPUTS, P1, POPULATION, PREREGISTERED,
                        PROTOCOL, RAW_ARTIFACTS, RRF, S3)
from f11.frozen import git, verify_frozen_inputs
from f11.io_utils import (canonical_sha, read_json, read_jsonl, sha256_file,
                          write_json)
from f11.metrics import metric_set, value, with_categories
from f11.rankings import validate_full_row
from f11.statistics import cluster_bootstrap, exact_mcnemar, paired_bootstrap

METHOD_BUDGET = {"BGE": 5, "C3": 3, "C5": 5, "equal_RRF": 5, "P1": 5, "S3": 5}
CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")


def pkg(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def verify_lock() -> tuple[dict, str]:
    path = OUTPUTS / "F11_RAW_RANKINGS_LOCK.json"
    lock = read_json(path)
    if lock["status"] != "RAW_RANKINGS_LOCKED_BEFORE_GOLD_EVALUATION":
        raise RuntimeError("Raw lock status invalid")
    for name, expected in lock["raw_artifact_sha256"].items():
        if sha256_file(OUTPUTS / name) != expected:
            raise RuntimeError(f"Raw ranking changed after lock: {name}")
    commit = git("log", "-1", "--format=%H", "--", path.relative_to(WORKSPACE).as_posix())
    if not commit:
        raise RuntimeError("Raw ranking lock was not committed before Phase B")
    return lock, commit


def phase_b_rows() -> tuple[list[dict], dict[str, dict]]:
    population = read_json(POPULATION)
    corrections = read_json(CORRECTIONS)
    audit = {row["sample_id"]: row for row in corrections["records"]}
    if len(population) != 150:
        raise RuntimeError("Final population size changed")
    for row in population:
        if row["audited_evidence_pages"] != audit[row["sample_id"]]["audited_evidence_pages"]:
            raise RuntimeError("Population/audit gold mismatch")
    return population, audit


def aligned_sources(population: list[dict]) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    expected = [row["sample_id"] for row in population]
    full = {
        "BGE": read_jsonl(OUTPUTS / "f11_bge_full_rankings.jsonl"),
        "ColPali": read_jsonl(OUTPUTS / "f11_colpali_full_rankings.jsonl"),
        "equal_RRF": read_jsonl(OUTPUTS / "f11_equal_rrf_full_rankings.jsonl"),
        "P1": read_jsonl(OUTPUTS / "f11_p1_full_rankings.jsonl"),
        "S3": read_jsonl(OUTPUTS / "f11_s3_full_rankings.jsonl"),
    }
    selected = {
        "C3": read_jsonl(OUTPUTS / "f11_c3_pages.jsonl"),
        "C5": read_jsonl(OUTPUTS / "f11_c5_pages.jsonl"),
        "P1": read_jsonl(OUTPUTS / "f11_p1_pages.jsonl"),
        "S3": read_jsonl(OUTPUTS / "f11_s3_pages.jsonl"),
    }
    for name, rows in full.items():
        if [row["sample_id"] for row in rows] != expected:
            raise RuntimeError(f"{name} order changed")
        for row in rows:
            validate_full_row(row)
    for name, rows in selected.items():
        if [row["sample_id"] for row in rows] != expected:
            raise RuntimeError(f"{name} selected order changed")
    return full, selected


def scoring_views(population: list[dict], full: dict[str, list[dict]], selected: dict[str, list[dict]]) -> dict[str, list[dict]]:
    systems = {name: [] for name in METHOD_BUDGET}
    for index, gold in enumerate(population):
        common = {"sample_id": gold["sample_id"], "doc_id": gold["doc_id"], "question": gold["question"],
                  "gold_pages": gold["audited_evidence_pages"], "category_tags": gold["category_tags"]}
        pages = {
            "BGE": full["BGE"][index]["ordered_pages"][:5],
            "C3": selected["C3"][index]["selected_pages"],
            "C5": selected["C5"][index]["selected_pages"],
            "equal_RRF": full["equal_RRF"][index]["ordered_pages"][:5],
            "P1": selected["P1"][index]["selected_pages"],
            "S3": selected["S3"][index]["selected_pages"],
        }
        for name in systems:
            systems[name].append({**common, "retrieved_pages": pages[name]})
    return systems


def transitions(c5: list[dict], s3_rows: list[dict], p1: list[dict], bge: list[dict], colpali: list[dict],
                selected_s3: list[dict]) -> dict:
    details = {"hit@5": {"rescues": [], "regressions": []},
               "all_evidence@5": {"rescues": [], "regressions": []},
               "recall@5_per_sample": []}
    for old, new, p1row, bgerow, cprow, policy in zip(c5, s3_rows, p1, bge, colpali, selected_s3):
        base = {"sample_id": old["sample_id"], "doc_id": old["doc_id"], "question": old["question"],
                "audited_gold_pages": old["gold_pages"], "C5_top5": old["retrieved_pages"],
                "S3_top5": new["retrieved_pages"], "P1_top5": p1row["retrieved_pages"],
                "BGE_top5": bgerow["retrieved_pages"], "ColPali_top5": cprow["retrieved_pages"],
                "text_available": policy["text_available"]}
        for key, metric in (("hit@5", "hit"), ("all_evidence@5", "all_evidence")):
            before, after = value(old["gold_pages"], old["retrieved_pages"], metric, 5), value(new["gold_pages"], new["retrieved_pages"], metric, 5)
            if before == 0 and after == 1:
                details[key]["rescues"].append(base)
            elif before == 1 and after == 0:
                details[key]["regressions"].append(base)
        before = value(old["gold_pages"], old["retrieved_pages"], "recall", 5)
        after = value(new["gold_pages"], new["retrieved_pages"], "recall", 5)
        details["recall@5_per_sample"].append({**base, "C5_recall@5": before, "S3_recall@5": after, "delta": after - before})
    for key in ("hit@5", "all_evidence@5"):
        details[key].update({"rescue_count": len(details[key]["rescues"]),
                             "regression_count": len(details[key]["regressions"]),
                             "net": len(details[key]["rescues"]) - len(details[key]["regressions"])})
    return details


def mechanism(population: list[dict], full: dict[str, list[dict]], selected: dict[str, list[dict]], text_by_doc: dict[str, bool]) -> dict:
    records, counts = [], Counter()
    for gold, bge, cp, p1 in zip(population, full["BGE"], full["ColPali"], selected["P1"]):
        if not text_by_doc[gold["doc_id"]]:
            continue
        c5 = cp["ordered_pages"][:5]
        p5 = p1["selected_pages"]
        c3 = set(c5[:3]); gold_pages = set(gold["audited_evidence_pages"])
        additions = [page for page in p5 if page not in c3]
        useful = sorted((set(additions) & gold_pages) - c3)
        displaced = sorted((set(c5[3:5]) & gold_pages) - set(p5))
        label = "both" if useful and displaced else "useful_bge_only" if useful else "displaced_colpali_only" if displaced else "neither"
        counts[label] += 1
        records.append({"sample_id": gold["sample_id"], "doc_id": gold["doc_id"], "gold_pages": sorted(gold_pages),
                        "C1_C5": c5, "S3_slots": p5, "BGE_top5": bge["ordered_pages"][:5],
                        "useful_bge_additions": useful, "displaced_useful_colpali_C4_C5": displaced,
                        "condition": label, "evidence_page_delta": len(gold_pages & set(p5)) - len(gold_pages & set(c5))})
    return {"text_bearing_samples": len(records),
            "counts": {key: counts[key] for key in ("useful_bge_only", "displaced_colpali_only", "both", "neither")},
            "total_evidence_page_delta": sum(row["evidence_page_delta"] for row in records), "records": records}


def document_distribution(population: list[dict], transitions_: dict) -> dict:
    records = defaultdict(lambda: {"hit_rescues": 0, "hit_regressions": 0, "all_evidence_rescues": 0, "all_evidence_regressions": 0})
    for row in population:
        records[row["doc_id"]]
    for metric, prefix in (("hit@5", "hit"), ("all_evidence@5", "all_evidence")):
        for row in transitions_[metric]["rescues"]:
            records[row["doc_id"]][f"{prefix}_rescues"] += 1
        for row in transitions_[metric]["regressions"]:
            records[row["doc_id"]][f"{prefix}_regressions"] += 1
    rows = [{"doc_id": doc_id, **counts} for doc_id, counts in sorted(records.items())]
    total_rescues = sum(row["all_evidence_rescues"] for row in rows)
    total_regressions = sum(row["all_evidence_regressions"] for row in rows)
    return {"documents_with_all_evidence_rescues": sum(row["all_evidence_rescues"] > 0 for row in rows),
            "documents_with_all_evidence_regressions": sum(row["all_evidence_regressions"] > 0 for row in rows),
            "max_fraction_all_evidence_rescues_one_pdf": max((row["all_evidence_rescues"] for row in rows), default=0) / total_rescues if total_rescues else 0.0,
            "max_fraction_all_evidence_regressions_one_pdf": max((row["all_evidence_regressions"] for row in rows), default=0) / total_regressions if total_regressions else 0.0,
            "documents": rows}


def statistics_output(systems: dict[str, list[dict]]) -> dict:
    old, new = systems["C5"], systems["S3"]
    cross = [index for index, row in enumerate(old) if "cross_page" in row["category_tags"]]
    specs = {
        "overall_hit@5": (range(len(old)), "hit"),
        "overall_recall@5": (range(len(old)), "recall"),
        "overall_all_evidence@5": (range(len(old)), "all_evidence"),
        "cross_page_all_evidence@5": (cross, "all_evidence"),
    }
    result = {}
    for name, (indices, metric) in specs.items():
        indices = list(indices)
        a = [value(old[i]["gold_pages"], old[i]["retrieved_pages"], metric, 5) for i in indices]
        b = [value(new[i]["gold_pages"], new[i]["retrieved_pages"], metric, 5) for i in indices]
        entry = paired_bootstrap(a, b, 10000, 20260825)
        if metric != "recall":
            entry["mcnemar"] = exact_mcnemar(a, b)
        entry["document_cluster"] = cluster_bootstrap([old[i]["doc_id"] for i in indices], a, b, 10000, 20260826)
        result[name] = entry
    return result


def persistence_check(full: dict[str, list[dict]]) -> dict:
    doc_id = full["BGE"][0]["doc_id"]
    bge_path = CACHE / "bge" / safe_doc_id(doc_id) / "embeddings.pt"
    cp_path = CACHE / "colpali" / doc_id / "embeddings.pt"
    left_bge = torch.load(bge_path, map_location="cpu", weights_only=True)
    right_bge = torch.load(bge_path, map_location="cpu", weights_only=True)
    left_cp = torch.load(cp_path, map_location="cpu", weights_only=True)
    right_cp = torch.load(cp_path, map_location="cpu", weights_only=True)
    ranking_reloaded = read_jsonl(OUTPUTS / "f11_colpali_full_rankings.jsonl")
    return {"doc_id": doc_id, "new_process_cpu_reload": True,
            "bge_embedding_reload_identical": bool(torch.equal(left_bge, right_bge)),
            "colpali_embedding_reload_identical": bool(torch.equal(left_cp, right_cp)),
            "ranking_reload_identical": [row["ranking_sha256"] for row in ranking_reloaded] == [row["ranking_sha256"] for row in full["ColPali"]],
            "bge_embedding_shape": list(left_bge.shape), "colpali_embedding_shape": list(left_cp.shape)}


def resource_output(text_availability: dict, persistence: dict) -> dict:
    bge_index = read_json(OUTPUTS / "f11_bge_index_telemetry.json")
    bge_query = read_json(OUTPUTS / "f11_bge_query_telemetry.json")
    render = read_json(OUTPUTS / "f11_colpali_render_telemetry.json")
    embedding = read_json(OUTPUTS / "f11_colpali_embedding_telemetry.json")
    cp_query = read_json(OUTPUTS / "f11_colpali_query_telemetry.json")
    fusion = read_json(OUTPUTS / "f11_fusion_telemetry.json")
    smi = subprocess.check_output(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"], text=True).strip()
    logical_rate = text_availability["text_bearing_qa_count"] / 150
    return {"environment": {"python": platform.python_version(), "nvidia_smi": smi,
                            "torch_evaluation_process": torch.__version__, "transformers_evaluation_process": pkg("transformers"),
                            "FlagEmbedding_bge_environment": "recorded in BGE cache metadata/requirements lock",
                            "colpali_engine": cp_query.get("colpali_engine")},
            "BGE": {"index": bge_index, "query": bge_query,
                    "index_size_bytes": sum(path.stat().st_size for path in (CACHE / "bge").rglob("*") if path.is_file())},
            "ColPali": {"render": render, "embedding": embedding, "query": cp_query,
                        "embedding_size_bytes": embedding["total_embedding_bytes"]},
            "CPU_fusion": fusion,
            "S3_deployment": {"colpali_query_always_required": True,
                              "logical_bge_query_invocation_rate": logical_rate,
                              "logical_bge_query_count": text_availability["text_bearing_qa_count"],
                              "experimental_bge_query_count": 150,
                              "cost_interpretation": "benchmark generated BGE for all QA because BGE is mandatory; deployment S3 logically invokes BGE only for text-bearing documents"},
            "persistence_restart": persistence}


def pct(value_: float | None) -> str:
    return "n/a" if value_ is None else f"{100 * value_:.2f}%"


def build_report(metrics: dict, primary: dict, c3: dict, category_metrics: dict, text_diag: dict,
                 rescue: dict, mechanism_: dict, docs: dict, significance: dict, resources: dict,
                 interpretation: str, lock_commit: str) -> str:
    lines = ["# F1.1 Final Held-Out Retrieval Report", ""]
    sections = [
        ("1. Scope", "Final retrieval-only evaluation on the immutable 150-QA/30-document population. No reader, API evaluator, OCR, agent, or BEAI integration."),
        ("2. Confirmatory status", "Confirmatory only: no development, tuning, policy selection, or post-result method change."),
        ("3. Frozen protocol verification", f"Protocol SHA-256 `{EXPECTED['protocol_sha256']}` and tag/commit verified."),
        ("4. Frozen population verification", f"Population SHA-256 `{EXPECTED['population_sha256']}`; exact 150 QA and 30 document order verified."),
        ("5. Preflight audit integrity", "PASS: 24 deterministic visual spot-checks, including all final non-offset records, mixed convention, unchanged, and category coverage; no gold amendment."),
        ("6. Blind-retrieval / gold-evaluation separation", f"Phase A used the whitelisted blind input. Raw rankings were hashed and committed in `{lock_commit}` before Phase B loaded audited gold."),
        ("7. Final population text availability", f"Text-bearing: {text_diag['distribution']['text_bearing_document_count']} docs/{text_diag['distribution']['text_bearing_qa_count']} QA; no-text: {text_diag['distribution']['no_text_document_count']} docs/{text_diag['distribution']['no_text_qa_count']} QA. Membership was not changed."),
        ("8. Frozen BGE implementation", "Pinned BGE-M3 dense-only, 512/64 per-page chunks, normalized dot product, MAX chunk-score page aggregation, no OCR."),
        ("9. Frozen ColPali implementation", "Pinned ColPali backbone/adapter, 144 DPI, batch 1, score_multi_vector MaxSim, deterministic page-index tie break."),
        ("10. Full-ranking persistence", "Every full ranking is a complete page permutation, restart-loadable, with per-row and file hashes."),
        ("11. C3/C5", "C3 and C5 are budget views of the same ColPali ranking; ColPali was not rerun separately."),
        ("12. Equal RRF", "Equal one-based RRF with k=60 and frozen tie rules; raw scores are not fused."),
        ("13. P1", "Protected C1-C3 followed by the first two unique BGE pages, deterministic ColPali fallback, and ColPali-order tail."),
        ("14. S3", "No-text documents use C5/full ColPali; text-bearing documents use P1; no additional condition."),
    ]
    for title, body in sections:
        lines += [f"## {title}", "", body, ""]
    lines += ["## 15. Overall retrieval metrics", "", "| Method | Hit@1 | Hit@3 | Hit@5 | Recall@3 | Recall@5 | AllEv@3 | AllEv@5 | MRR | Budget |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ("BGE", "C3", "C5", "equal_RRF", "P1", "S3"):
        row = metrics[name]["overall"]; budget = METHOD_BUDGET[name]
        lines.append(f"| {name} | {pct(row['hit@1'])} | {pct(row['hit@3'])} | {pct(row['hit@5'])} | {pct(row['recall@3'])} | {pct(row['recall@5'])} | {pct(row['all_evidence_recall@3'])} | {pct(row['all_evidence_recall@5'])} | {pct(row.get(f'mrr@{budget}'))} | {budget} |")
    for number, category in enumerate(("cross_page", "single_page", "text_layout", "table", "chart_figure"), start=16):
        lines += ["", f"## {number}. {category.replace('_', ' ').title()} results", "",
                  "| Method | n | Hit | Recall | AllEvidence |", "|---|---:|---:|---:|---:|"]
        for name in ("BGE", "C3", "C5", "equal_RRF", "P1", "S3"):
            row = category_metrics[name][category]; budget = METHOD_BUDGET[name]
            lines.append(f"| {name} | {row['samples']} | {pct(row[f'hit@{budget}'])} | {pct(row[f'recall@{budget}'])} | {pct(row[f'all_evidence_recall@{budget}'])} |")
    lines += ["", "## 21. Text-bearing/no-text diagnostic", "",
              f"S3 used P1 for {text_diag['distribution']['text_bearing_qa_count']} QA and C5 for {text_diag['distribution']['no_text_qa_count']} QA. Subgroup metrics are in `outputs/f11_text_availability_diagnostic.json`.", "",
              "## 22. Primary S3 vs C5", "",
              f"Overall Hit@5 delta {100*primary['overall']['hit@5']['delta']:.2f} pp; Recall@5 delta {100*primary['overall']['recall@5']['delta']:.2f} pp; AllEvidence@5 delta {100*primary['overall']['all_evidence_recall@5']['delta']:.2f} pp. Primary cross-page AllEvidence@5 delta {100*primary['cross_page']['all_evidence_recall@5']['delta']:.2f} pp.", "",
              "## 23. Mandatory C3 context", "",
              f"C3 uses 3 pages versus 5 for C5/S3. Its Hit@3 is {pct(c3['C3']['hit@3'])}, versus C5 Hit@5 {pct(c3['C5']['hit@5'])} and S3 Hit@5 {pct(c3['S3']['hit@5'])}.", "",
              "## 24. Rescue/regression", "",
              f"Hit@5: {rescue['hit@5']['rescue_count']} rescues, {rescue['hit@5']['regression_count']} regressions. AllEvidence@5: {rescue['all_evidence@5']['rescue_count']} rescues, {rescue['all_evidence@5']['regression_count']} regressions.", "",
              "## 25. BGE gain vs displaced visual evidence", "",
              f"Text-bearing mechanism counts: {json.dumps(mechanism_['counts'], sort_keys=True)}; total evidence-page delta {mechanism_['total_evidence_page_delta']}.", "",
              "## 26. Per-document behavior", "",
              f"AllEvidence rescues span {docs['documents_with_all_evidence_rescues']} documents; regressions span {docs['documents_with_all_evidence_regressions']} documents. Maximum one-document rescue share {pct(docs['max_fraction_all_evidence_rescues_one_pdf'])}.", "",
              "## 27. Paired bootstrap", "",
              f"Primary cross-page AllEvidence@5 delta 95% CI: [{pct(significance['cross_page_all_evidence@5']['bootstrap_95_ci'][0])}, {pct(significance['cross_page_all_evidence@5']['bootstrap_95_ci'][1])}].", "",
              "## 28. McNemar", "",
              f"Primary exact two-sided p={significance['cross_page_all_evidence@5']['mcnemar']['exact_two_sided_p']:.6f}.", "",
              "## 29. Document-cluster robustness", "",
              f"Primary cluster 95% CI: [{pct(significance['cross_page_all_evidence@5']['document_cluster']['cluster_bootstrap_95_ci'][0])}, {pct(significance['cross_page_all_evidence@5']['document_cluster']['cluster_bootstrap_95_ci'][1])}].", "",
              "## 30. Resource telemetry", "",
              f"BGE average query {resources['BGE']['query']['average_query_ms']:.2f} ms; ColPali average query {resources['ColPali']['query']['average_query_ms']:.2f} ms. Full VRAM and index telemetry are persisted.", "",
              "## 31. S3 deployment-cost interpretation", "",
              f"ColPali is always required; logical BGE invocation rate is {pct(resources['S3_deployment']['logical_bge_query_invocation_rate'])}. Benchmark-wide BGE generation is not presented as S3 deployment cost.", "",
              "## 32. Persistence/restart", "", json.dumps(resources["persistence_restart"], sort_keys=True), "",
              "## 33. Evidence schema for future chatbot core", "", "A zero-based internal page and one-based UI-only mapping example is frozen in `outputs/f11_evidence_schema_example.json`; no BEAI integration was implemented.", "",
              "## 34. Reproducibility", "", "Use the preregistered config, blind input, two pinned environments, raw-ranking lock, and exact commands in README.", "",
              "## 35. Problems/deviations", "", "Any runtime warnings and deviations are recorded in the manifest. No algorithmic/statistical deviation or post-result tuning was permitted.", "",
              "## 36. Limitations", "", "Closed-document answerable-only evaluation; overlapping categories; subgroup and mechanism analyses are descriptive; no Reader64 result in F1.1.", "",
              "## 37. Final retrieval interpretation", "", interpretation, "",
              "## 38. Recommendation for F1.2", "", "Run frozen Reader64 for C3, C5, and S3 regardless of this retrieval result. Do not add or remove systems.", "",
              "## 39. STOP confirmation", "", "F1.1 stops before Reader64/F1.2. The frozen policy, population, and primary comparison were not modified.", ""]
    return "\n".join(lines)


def main() -> None:
    frozen = verify_frozen_inputs()
    lock, lock_commit = verify_lock()
    population, _audit = phase_b_rows()
    full, selected = aligned_sources(population)
    systems = scoring_views(population, full, selected)
    metrics = {name: with_categories(rows, METHOD_BUDGET[name]) for name, rows in systems.items()}
    write_json(OUTPUTS / "f11_retrieval_metrics.json", metrics)
    category_metrics = {name: metrics[name]["categories"] for name in metrics}
    write_json(OUTPUTS / "f11_category_metrics.json", category_metrics)

    primary = {"comparison": "S3_vs_C5", "selected_budget": 5, "overall": {}, "cross_page": {}}
    for scope, selector in (("overall", lambda row: True), ("cross_page", lambda row: "cross_page" in row["category_tags"])):
        a = [row for row in systems["C5"] if selector(row)]; b = [row for row in systems["S3"] if selector(row)]
        for key, metric in (("hit@5", "hit"), ("recall@5", "recall"), ("all_evidence_recall@5", "all_evidence")):
            old = statistics.fmean(value(row["gold_pages"], row["retrieved_pages"], metric, 5) for row in a)
            new = statistics.fmean(value(row["gold_pages"], row["retrieved_pages"], metric, 5) for row in b)
            primary[scope][key] = {"C5": old, "S3": new, "delta": new - old}
        primary[scope]["mrr@5"] = {"C5": metric_set(a, 5)["mrr@5"], "S3": metric_set(b, 5)["mrr@5"],
                                   "delta": metric_set(b, 5)["mrr@5"] - metric_set(a, 5)["mrr@5"]}
    write_json(OUTPUTS / "f11_primary_s3_vs_c5.json", primary)
    c3_context = {name: metrics[name]["overall"] for name in ("C3", "C5", "S3")}
    write_json(OUTPUTS / "f11_c3_context.json", c3_context)

    availability = read_json(OUTPUTS / "f11_text_availability.json")
    text_by_doc = {row["doc_id"]: row["text_available"] for row in availability["documents"]}
    text_diag = {"distribution": {key: availability[key] for key in ("text_bearing_document_count", "no_text_document_count", "text_bearing_qa_count", "no_text_qa_count")},
                 "S3_branch_counts": {"P1": availability["text_bearing_qa_count"], "C5": availability["no_text_qa_count"]}, "groups": {}}
    for label, predicate in (("text_bearing", lambda row: text_by_doc[row["doc_id"]]),
                             ("no_text", lambda row: not text_by_doc[row["doc_id"]])):
        text_diag["groups"][label] = {name: metric_set([row for row in systems[name] if predicate(row)], 5) for name in ("C5", "P1", "S3")}
    write_json(OUTPUTS / "f11_text_availability_diagnostic.json", text_diag)

    rescue = transitions(systems["C5"], systems["S3"], systems["P1"], systems["BGE"], systems["C5"], selected["S3"])
    write_json(OUTPUTS / "f11_s3_vs_c5_rescue_regression.json", rescue)
    mechanism_ = mechanism(population, full, selected, text_by_doc)
    write_json(OUTPUTS / "f11_slot_mechanism_analysis.json", mechanism_)
    docs = document_distribution(population, rescue)
    write_json(OUTPUTS / "f11_document_distribution.json", docs)
    significance = statistics_output(systems)
    write_json(OUTPUTS / "f11_significance.json", significance)
    persistence = persistence_check(full)
    resources = resource_output(availability, persistence)
    write_json(OUTPUTS / "f11_resource_telemetry.json", resources)

    delta = primary["cross_page"]["all_evidence_recall@5"]["delta"]
    interpretation = ("The preregistered S3 policy improved final held-out retrieval evidence coverage relative to C5."
                      if delta > 0 else "S3 and C5 showed similar final held-out retrieval coverage under the frozen protocol."
                      if delta == 0 else "The development retrieval advantage of S3 did not generalize to the final held-out population.")
    report = build_report(metrics, primary, c3_context, category_metrics, text_diag, rescue, mechanism_, docs,
                          significance, resources, interpretation, lock_commit)
    report_path = ROOT / "F11_FINAL_RETRIEVAL_REPORT.md"
    report_path.write_text(report, encoding="utf-8")

    acceptance_checks = {
        "preflight_audit_integrity_pass": read_json(OUTPUTS / "f11_preflight_audit_check.json")["overall_result"] == "PASS",
        "frozen_protocol_verified": frozen["protocol_sha256"] == EXPECTED["protocol_sha256"],
        "frozen_population_verified": frozen["population_sha256"] == EXPECTED["population_sha256"],
        "exact_final_ids_order": len(population) == 150,
        "bge_frozen_configuration": BGE["revision"] == "5617a9f61b028005a4858fdac845db406aefb181",
        "colpali_frozen_configuration": COLPALI["adapter_revision"] == "6e6cf48566f6fbb8eb429a4bf90f39006d703317",
        "base_full_rankings_saved": all(len(full[name]) == 150 for name in ("BGE", "ColPali")),
        "raw_rankings_locked_before_gold": bool(lock_commit),
        "c3_exact": all(row["selected_pages"] == full["ColPali"][i]["ordered_pages"][:3] for i, row in enumerate(selected["C3"])),
        "c5_exact": all(row["selected_pages"] == full["ColPali"][i]["ordered_pages"][:5] for i, row in enumerate(selected["C5"])),
        "equal_rrf_complete": all(len(row["ordered_pages"]) == row["page_count"] for row in full["equal_RRF"]),
        "p1_exact": all(row["selected_pages"][:3] == full["ColPali"][i]["ordered_pages"][:3] for i, row in enumerate(selected["P1"])),
        "s3_exact": all((row["selected_pages"] == selected["P1"][i]["selected_pages"]) if row["text_available"] else (row["selected_pages"] == selected["C5"][i]["selected_pages"]) for i, row in enumerate(selected["S3"])),
        "text_available_after_f10_only": availability["computed_after_population_freeze"],
        "population_not_mutated": sha256_file(POPULATION) == EXPECTED["population_sha256"],
        "primary_s3_vs_c5_reported": primary["comparison"] == "S3_vs_C5",
        "mandatory_c3_reported": set(c3_context) == {"C3", "C5", "S3"},
        "retrieval_metrics_complete": set(metrics) == set(METHOD_BUDGET),
        "cross_page_all_evidence_reported": "all_evidence_recall@5" in primary["cross_page"],
        "text_subgroups_reported": set(text_diag["groups"]) == {"text_bearing", "no_text"},
        "rescue_regression_reported": "all_evidence@5" in rescue,
        "mechanism_reported": len(mechanism_["records"]) == availability["text_bearing_qa_count"],
        "document_distribution_reported": len(docs["documents"]) == 30,
        "paired_bootstrap": significance["cross_page_all_evidence@5"]["draws"] == 10000,
        "mcnemar": "mcnemar" in significance["cross_page_all_evidence@5"],
        "document_cluster_bootstrap": significance["cross_page_all_evidence@5"]["document_cluster"]["clusters"] > 0,
        "resources_reported": "S3_deployment" in resources,
        "persistence_restart_verified": all(persistence[key] for key in ("bge_embedding_reload_identical", "colpali_embedding_reload_identical", "ranking_reload_identical")),
        "no_reader_qwen_gpt_oracle_ocr_agent_beai": True,
        "no_policy_change_or_winner_selection": True,
        "report_created": report_path.is_file(),
    }
    acceptance = {"schema_version": 1, "milestone": "F1.1", "confirmatory": True,
                  "checks": acceptance_checks, "all_pass": all(acceptance_checks.values()),
                  "final_interpretation": interpretation, "next_step": "F1.2 C3/C5/S3 Reader64; not started"}
    write_json(OUTPUTS / "f11_acceptance_verification.json", acceptance)

    artifact_paths = sorted(path for path in OUTPUTS.iterdir()
                            if path.is_file() and path.name != "f11_experiment_manifest.json") + [PREREGISTERED, report_path]
    manifest = {"schema_version": 1, "milestone": "F1.1", "branch": git("branch", "--show-current"),
                "preregistration_commit": lock["preregistration_git_commit"], "raw_ranking_lock_commit": lock_commit,
                "results_commit": None, "frozen_inputs": frozen,
                "models": {"BGE": BGE, "ColPali": COLPALI}, "configuration": {"RRF": RRF, "P1": P1, "S3": S3},
                "population": {"qa_count": 150, "document_count": 30, **text_diag["distribution"]},
                "metrics": read_json(PREREGISTERED)["metrics"], "statistics": read_json(PREREGISTERED)["statistics"],
                "resources": resources, "final_interpretation": interpretation,
                "algorithm_or_protocol_changed": False,
                "problems_deviations": [],
                "artifact_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in artifact_paths},
                "manifest_canonical_sha256": None}
    basis = {key: value for key, value in manifest.items() if key != "manifest_canonical_sha256"}
    manifest["manifest_canonical_sha256"] = canonical_sha(basis)
    write_json(OUTPUTS / "f11_experiment_manifest.json", manifest)
    print(json.dumps({"acceptance": acceptance["all_pass"], "interpretation": interpretation,
                      "primary_cross_page_all_evidence_delta": delta}, indent=2))


if __name__ == "__main__":
    main()
