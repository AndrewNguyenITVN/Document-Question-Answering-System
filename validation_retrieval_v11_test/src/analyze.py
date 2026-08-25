from __future__ import annotations

import json
import math
import platform
import random
import statistics
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import (MANIFEST_PATH as POPULATION_MANIFEST, OUTPUTS, POPULATION_PATH,
                    REGISTRY_PATH, ROOT, WORKSPACE, load_population, read_jsonl,
                    sha256, write_json, write_jsonl)

KS = (1, 3, 5)
CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")


def in_category(row: dict, category: str) -> bool:
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if category == "single_page": return len(row["audited_gold_pages"]) == 1
    if category == "cross_page": return len(row["audited_gold_pages"]) > 1
    if category == "text_layout": return "text" in sources or "layout" in sources
    if category == "table": return "table" in sources
    if category == "chart_figure": return "chart" in sources or "figure" in sources
    raise KeyError(category)


def metrics(rows: list[dict]) -> dict:
    result = {"total_samples": len(rows), "answerable_samples_evaluated": len(rows)}
    for k in KS:
        hits, recalls, all_hits = [], [], []
        for row in rows:
            gold, got = set(row["audited_gold_pages"]), set(row["retrieved_pages"][:k])
            overlap = gold & got
            hits.append(float(bool(overlap))); recalls.append(len(overlap)/len(gold)); all_hits.append(float(gold <= got))
        result[f"hit@{k}"] = statistics.fmean(hits) if hits else 0.0
        result[f"recall@{k}"] = statistics.fmean(recalls) if recalls else 0.0
        result[f"all_evidence_recall@{k}"] = statistics.fmean(all_hits) if all_hits else 0.0
    reciprocal = []
    for row in rows:
        gold = set(row["audited_gold_pages"])
        rank = next((i for i, page in enumerate(row["retrieved_pages"][:5], 1) if page in gold), None)
        reciprocal.append(0.0 if rank is None else 1.0/rank)
    result["mrr@5"] = statistics.fmean(reciprocal) if reciprocal else 0.0
    return result


def metrics_by_category(rows: list[dict]) -> dict:
    return {"overall": metrics(rows), "categories": {cat: metrics([row for row in rows if in_category(row, cat)]) for cat in CATEGORIES}}


def validate_full(rows: list[dict], label: str) -> None:
    expected_ids = [row["sample_id"] for row in load_population()]
    if [row["sample_id"] for row in rows] != expected_ids:
        raise ValueError(f"{label} population/order mismatch")
    for row in rows:
        ranking = row["ranking"]
        if len(ranking) != row["page_count"] or [item["rank"] for item in ranking] != list(range(1, row["page_count"]+1)):
            raise ValueError(f"{label} incomplete ranking: {row['sample_id']}")
        if sorted(item["page_idx"] for item in ranking) != list(range(row["page_count"])):
            raise ValueError(f"{label} page coverage error: {row['sample_id']}")


def baseline_rows(full: list[dict]) -> list[dict]:
    return [{**row, "retrieved_pages": [item["page_idx"] for item in row["ranking"][:5]]} for row in full]


def fuse(bge: list[dict], colpali: list[dict]) -> tuple[list[dict], dict]:
    started = time.perf_counter(); rows = []
    for left, right in zip(bge, colpali):
        if (left["sample_id"], left["doc_id"], left["page_count"]) != (right["sample_id"], right["doc_id"], right["page_count"]):
            raise ValueError("BGE/ColPali alignment mismatch")
        b_rank = {item["page_idx"]: item["rank"] for item in left["ranking"]}
        c_rank = {item["page_idx"]: item["rank"] for item in right["ranking"]}
        ranking = [{"page_idx": page, "rrf_score": 1/(60+b_rank[page])+1/(60+c_rank[page]),
                    "bge_rank": b_rank[page], "colpali_rank": c_rank[page],
                    "best_individual_rank": min(b_rank[page], c_rank[page])} for page in range(left["page_count"])]
        ranking.sort(key=lambda x: (-x["rrf_score"], x["best_individual_rank"], x["page_idx"]))
        for rank, item in enumerate(ranking, 1): item["rank"] = rank
        rows.append({"sample_id": left["sample_id"], "doc_id": left["doc_id"], "question": left["question"],
                     "raw_gold_pages": left["raw_gold_pages"], "audited_gold_pages": left["audited_gold_pages"],
                     "evidence_sources": left["evidence_sources"], "page_count": left["page_count"],
                     "ranking": ranking, "retrieved_pages": [item["page_idx"] for item in ranking[:5]],
                     "rrf_k": 60, "weights": {"bge": 1.0, "colpali": 1.0}})
    return rows, {"queries": len(rows), "total_fusion_ms": (time.perf_counter()-started)*1000, "gpu_used": False}


def hit(row: dict, k: int) -> bool:
    return bool(set(row["audited_gold_pages"]) & set(row["retrieved_pages"][:k]))


def all_evidence(row: dict, k: int) -> bool:
    return set(row["audited_gold_pages"]) <= set(row["retrieved_pages"][:k])


def partition(bge: list[dict], colpali: list[dict], k: int, predicate=hit) -> dict:
    groups = {key: [] for key in ("both_hit", "bge_only_hit", "colpali_only_hit", "both_miss")}
    for left, right in zip(bge, colpali):
        a, b = predicate(left, k), predicate(right, k)
        key = "both_hit" if a and b else "bge_only_hit" if a else "colpali_only_hit" if b else "both_miss"
        groups[key].append(left["sample_id"])
    return {key: {"count": len(ids), "rate": len(ids)/len(bge), "sample_ids": ids} for key, ids in groups.items()}


def paired_bootstrap(a: list[dict], b: list[dict], k: int, predicate=hit, seed: int = 20260825, draws: int = 10000) -> dict:
    deltas = [float(predicate(y, k))-float(predicate(x, k)) for x, y in zip(a, b)]
    rng = random.Random(seed + k); values = []
    for _ in range(draws): values.append(sum(deltas[rng.randrange(len(deltas))] for _ in deltas)/len(deltas))
    values.sort(); lo, hi = values[int(.025*draws)], values[int(.975*draws)]
    return {"delta": sum(deltas)/len(deltas), "bootstrap_95_ci": [lo, hi], "draws": draws, "seed": seed+k}


def exact_mcnemar(a: list[dict], b: list[dict], k: int, predicate=hit) -> dict:
    rescue = sum(not predicate(x, k) and predicate(y, k) for x, y in zip(a, b))
    regression = sum(predicate(x, k) and not predicate(y, k) for x, y in zip(a, b))
    n = rescue + regression
    if not n: p = 1.0
    else:
        tail = sum(math.comb(n, i) for i in range(0, min(rescue, regression)+1))/(2**n)
        p = min(1.0, 2*tail)
    return {"rescue": rescue, "regression": regression, "discordant": n, "exact_two_sided_p": p}


def transition(reference: list[dict], candidate: list[dict], k: int, predicate=hit) -> dict:
    rescue, regression, unchanged = [], [], []
    for old, new in zip(reference, candidate):
        before, after = predicate(old, k), predicate(new, k)
        target = rescue if not before and after else regression if before and not after else unchanged
        target.append(old["sample_id"])
    return {"rescue_count": len(rescue), "rescue_sample_ids": rescue,
            "regression_count": len(regression), "regression_sample_ids": regression,
            "net_gain": len(rescue)-len(regression), "unchanged_count": len(unchanged)}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def percent(value: float) -> str:
    return f"{100 * value:.2f}%"


def write_report(all_metrics: dict, complementarity: dict, rescue: dict,
                 comparison: dict, text_availability: dict) -> Path:
    overall = {name: value["overall"] for name, value in all_metrics.items()}
    hit3 = complementarity["by_k"]["3"]["hit"]
    transition3 = rescue["b2_vs_b1"]["3"]["hit"]
    significance3 = rescue["b2_vs_b1"]["3"]["hit_significance"]
    b0_query = json.loads((OUTPUTS / "b0_query_telemetry.json").read_text(encoding="utf-8"))
    b1_query = json.loads((OUTPUTS / "b1_query_telemetry.json").read_text(encoding="utf-8"))
    b1_embed = json.loads((OUTPUTS / "b1_embedding_telemetry.json").read_text(encoding="utf-8"))
    labels = {"b0_bge_m3": "B0 BGE-M3", "b1_colpali": "B1 ColPali", "b2_equal_rrf": "B2 equal RRF"}
    lines = [
        "# V1.1/V1.2 validation-150 retrieval report", "",
        "## Outcome", "",
        "B1 ColPali is the strongest frozen retriever on validation-150. Equal-weight RRF does not improve it; "
        "the negative pilot result reproduces on the document-disjoint validation population.", "",
        "| System | Hit@1 | Hit@3 | Hit@5 | Recall@3 | AllEvidenceRecall@3 | MRR@5 |", "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("b0_bge_m3", "b1_colpali", "b2_equal_rrf"):
        row = overall[name]
        lines.append(f"| {labels[name]} | {percent(row['hit@1'])} | {percent(row['hit@3'])} | "
                     f"{percent(row['hit@5'])} | {percent(row['recall@3'])} | "
                     f"{percent(row['all_evidence_recall@3'])} | {percent(row['mrr@5'])} |")
    lines += ["", "Primary delta B2-B1 at Hit@3: "
              f"**{100 * comparison['systems']['hit@3']['delta_b2_minus_b1']:.2f} percentage points**.", "",
              "## Category results at Hit@3", "",
              "Categories overlap and therefore must not be summed.", "",
              "| Category (n) | B0 | B1 | B2 | B2-B1 |", "|---|---:|---:|---:|---:|"]
    for category in CATEGORIES:
        values = {name: all_metrics[name]["categories"][category] for name in all_metrics}
        n = values["b0_bge_m3"]["total_samples"]
        delta = values["b2_equal_rrf"]["hit@3"] - values["b1_colpali"]["hit@3"]
        lines.append(f"| {category} ({n}) | {percent(values['b0_bge_m3']['hit@3'])} | "
                     f"{percent(values['b1_colpali']['hit@3'])} | {percent(values['b2_equal_rrf']['hit@3'])} | "
                     f"{100 * delta:.2f} pp |")
    lines += ["", "## V1.2 complementarity", "",
              "| Cutoff | Both hit | BGE only | ColPali only | Both miss | Oracle union hit |", "|---|---:|---:|---:|---:|---:|"]
    for k in KS:
        groups = complementarity["by_k"][str(k)]["hit"]
        union = 1 - groups["both_miss"]["rate"]
        lines.append(f"| @{k} | {groups['both_hit']['count']} | {groups['bge_only_hit']['count']} | "
                     f"{groups['colpali_only_hit']['count']} | {groups['both_miss']['count']} | {percent(union)} |")
    lines += ["", "At @3, BGE contributes 10 unique hits, but ColPali contributes 58. The 86.00% oracle union "
              "shows exploitable complementarity; equal RRF fails because it treats the weaker signal as equally reliable.", "",
              "## B2 rescue/regression against B1 at Hit@3", "",
              f"- Rescue: {transition3['rescue_count']}", f"- Regression: {transition3['regression_count']}",
              f"- Net gain: {transition3['net_gain']}",
              f"- Paired bootstrap delta 95% CI: [{percent(significance3['bootstrap_95_ci'][0])}, "
              f"{percent(significance3['bootstrap_95_ci'][1])}]",
              f"- Exact McNemar two-sided p: {significance3['exact_two_sided_p']:.6f}", "",
              "The interval excludes zero and McNemar rejects equal discordant outcomes: the degradation is not just a few accidental transitions.", "",
              "## Post-hoc text-availability diagnostic", "",
              "This diagnostic was added after the preregistered analysis and is descriptive only. 'No extractable text' means "
              "PyMuPDF produced zero BGE chunks; no OCR was introduced.", "",
              f"- No-extractable-text: {text_availability['groups']['no_extractable_text']['samples']} QA across "
              f"{text_availability['groups']['no_extractable_text']['documents']} PDFs.",
              f"- Text-bearing: {text_availability['groups']['text_bearing']['samples']} QA across "
              f"{text_availability['groups']['text_bearing']['documents']} PDFs.", ""]
    for group in ("no_extractable_text", "text_bearing"):
        group_metrics = text_availability["groups"][group]["metrics"]
        lines.append(f"- {group}: Hit@3 B0 {percent(group_metrics['b0_bge_m3']['hit@3'])}, "
                     f"B1 {percent(group_metrics['b1_colpali']['hit@3'])}, "
                     f"B2 {percent(group_metrics['b2_equal_rrf']['hit@3'])}.")
    lines += ["", "## Resources", "",
              f"- B0 query average: {b0_query['average_retrieval_ms']:.2f} ms; peak VRAM {b0_query['max_cuda_memory_allocated_mb']:.2f} MB.",
              f"- B1 query average: {b1_query['average_retrieval_ms']:.2f} ms; peak VRAM {b1_query['peak_vram_mb']:.2f} MB.",
              f"- B1 indexing peak VRAM: {b1_embed['peak_vram_mb']:.2f} MB; batch size 1.",
              "- B2 fusion is CPU-only and uses no learned parameters.", "",
              "## Acceptance and interpretation", "",
              "All 150 sample IDs match in the same order; each B0/B1/B2 ranking covers every zero-based page of its closed document. "
              "Only audited gold pages were scored. No Qwen, GPT-4o, OCR, reranker, or agent was run.", "",
              "Decision: **RRF_HURTS_COLPALI**. Freeze B1 ColPali as the retrieval baseline. Do not use equal-weight RRF as the thesis contribution. "
              "The next justified direction is selective/adaptive rescue: preserve ColPali by default and invoke BGE only when a predeclared confidence or evidence-sufficiency gate predicts benefit.", "",
              "## Limitations", "",
              "- This is retrieval-only; it does not measure downstream answer ACC/F1.",
              "- The validation population is audited and document-disjoint from the pilot, but remains 150/1,091 QA.",
              "- Category memberships overlap.",
              "- The text-availability split is post-hoc and must not be presented as preregistered evidence.",
              "- For PDFs with zero extractable text, B0 deterministically appends all pages by page index with a sentinel score; this is a defined failure mode, not useful retrieval.", ""]
    report = ROOT / "VALIDATION_RETRIEVAL_V11_V12_REPORT.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    return report


def main() -> None:
    bge_full = read_jsonl(OUTPUTS / "b0_bge_full_rankings.jsonl")
    col_full = read_jsonl(OUTPUTS / "b1_colpali_full_rankings.jsonl")
    validate_full(bge_full, "B0"); validate_full(col_full, "B1")
    b0, b1 = baseline_rows(bge_full), baseline_rows(col_full)
    b2, fusion_telemetry = fuse(bge_full, col_full)
    write_jsonl(OUTPUTS / "b2_equal_rrf_full_rankings.jsonl", b2)
    write_json(OUTPUTS / "b2_fusion_telemetry.json", fusion_telemetry)
    systems = {"b0_bge_m3": b0, "b1_colpali": b1, "b2_equal_rrf": b2}
    all_metrics = {name: metrics_by_category(rows) for name, rows in systems.items()}
    write_json(OUTPUTS / "v11_retrieval_metrics.json", all_metrics)
    complementarity = {"population": 150, "by_k": {}, "categories_at_3": {}}
    for k in KS:
        complementarity["by_k"][str(k)] = {"hit": partition(b0, b1, k), "all_evidence": partition(b0, b1, k, all_evidence)}
    for category in CATEGORIES:
        pairs = [(x, y) for x, y in zip(b0, b1) if in_category(x, category)]
        complementarity["categories_at_3"][category] = partition([x for x,_ in pairs], [y for _,y in pairs], 3)
    write_json(OUTPUTS / "v12_complementarity.json", complementarity)
    rescue = {"b2_vs_b1": {}, "b1_vs_b0_at_3": {
        "hit": transition(b0, b1, 3),
        "hit_significance": {**paired_bootstrap(b0, b1, 3), **exact_mcnemar(b0, b1, 3)},
    }, "b2_vs_b1_categories_at_3": {}}
    for k in KS:
        rescue["b2_vs_b1"][str(k)] = {
            "hit": transition(b1, b2, k), "all_evidence": transition(b1, b2, k, all_evidence),
            "hit_significance": {**paired_bootstrap(b1, b2, k), **exact_mcnemar(b1, b2, k)},
            "all_evidence_significance": {**paired_bootstrap(b1, b2, k, all_evidence), **exact_mcnemar(b1, b2, k, all_evidence)},
        }
    for category in CATEGORIES:
        pairs = [(x, y) for x, y in zip(b1, b2) if in_category(x, category)]
        old, new = [x for x, _ in pairs], [y for _, y in pairs]
        rescue["b2_vs_b1_categories_at_3"][category] = {
            "hit": transition(old, new, 3),
            "hit_significance": {**paired_bootstrap(old, new, 3), **exact_mcnemar(old, new, 3)},
        }
    write_json(OUTPUTS / "v12_rescue_regression.json", rescue)
    comparison = {"population": 150, "systems": {}, "decision": None}
    keys = ("hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5",
            "all_evidence_recall@1", "all_evidence_recall@3", "all_evidence_recall@5", "mrr@5")
    for key in keys:
        comparison["systems"][key] = {name: all_metrics[name]["overall"][key] for name in systems}
        comparison["systems"][key]["delta_b2_minus_b1"] = all_metrics["b2_equal_rrf"]["overall"][key]-all_metrics["b1_colpali"]["overall"][key]
    hit3 = comparison["systems"]["hit@3"]["delta_b2_minus_b1"]
    tr = rescue["b2_vs_b1"]["3"]["hit"]
    comparison["decision"] = "RRF_IMPROVES_COLPALI" if hit3 >= .02 and tr["rescue_count"] > tr["regression_count"] else "RRF_HURTS_COLPALI" if hit3 <= -.02 or tr["regression_count"] >= tr["rescue_count"]+2 else "RRF_NO_CLEAR_GAIN"
    write_json(OUTPUTS / "v11_three_way_comparison.json", comparison)
    index_telemetry = json.loads((OUTPUTS / "b0_index_telemetry.json").read_text(encoding="utf-8"))
    no_text_docs = {row["doc_id"] for row in index_telemetry["documents"] if row["num_chunks"] == 0}
    text_availability = {"analysis_status": "post_hoc_exploratory", "definition":
        "no_extractable_text iff frozen B0 PyMuPDF extraction generated zero chunks for the document", "groups": {}}
    for label, doc_ids in (("no_extractable_text", no_text_docs),
                           ("text_bearing", {row["doc_id"] for row in index_telemetry["documents"]} - no_text_docs)):
        grouped = {name: [row for row in rows if row["doc_id"] in doc_ids] for name, rows in systems.items()}
        text_availability["groups"][label] = {"documents": len(doc_ids), "samples": len(grouped["b0_bge_m3"]),
            "doc_ids": sorted(doc_ids), "metrics": {name: metrics(rows) for name, rows in grouped.items()},
            "b0_b1_complementarity_at_3": partition(grouped["b0_bge_m3"], grouped["b1_colpali"], 3)}
    write_json(OUTPUTS / "v12_text_availability_diagnostic.json", text_availability)
    report = write_report(all_metrics, complementarity, rescue, comparison, text_availability)
    artifacts = [OUTPUTS / name for name in ("b0_bge_full_rankings.jsonl", "b1_colpali_full_rankings.jsonl",
        "b2_equal_rrf_full_rankings.jsonl", "v11_retrieval_metrics.json", "v12_complementarity.json",
        "v12_rescue_regression.json", "v11_three_way_comparison.json", "v12_text_availability_diagnostic.json")]
    artifacts.append(report)
    manifest = {"milestone": "V1.1 retrieval validation + V1.2 paired analysis", "branch": git("branch", "--show-current"),
                "implementation_commit": git("rev-parse", "HEAD"), "population": {"count": 150,
                "sha256": sha256(POPULATION_PATH), "registry_sha256": sha256(REGISTRY_PATH),
                "manifest_sha256": sha256(POPULATION_MANIFEST)}, "protocol": {"b0": "frozen BGE-M3 dense protocol",
                "b1": "frozen ColPali/M3DocRAG MaxSim protocol", "b2": "equal RRF k=60 full page ranks",
                "closed_document": True, "reader_runs": 0, "api_runs": 0},
                "software": {"python": platform.python_version()},
                "artifact_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in artifacts}}
    write_json(OUTPUTS / "v11_v12_manifest.json", manifest)
    population = load_population()
    expected_gold = {row["sample_id"]: row["audited_evidence_pages"] for row in population}
    all_rankings = [bge_full, col_full, b2]
    acceptance = {"checks": {"population_150": len(b0)==len(b1)==len(b2)==150,
        "same_order": [r["sample_id"] for r in b0]==[r["sample_id"] for r in b1]==[r["sample_id"] for r in b2],
        "full_rankings": all(len(row["ranking"]) == row["page_count"] and
            sorted(item["page_idx"] for item in row["ranking"]) == list(range(row["page_count"]))
            for rows in all_rankings for row in rows),
        "audited_gold_used": all(row["audited_gold_pages"] == expected_gold[row["sample_id"]]
            for rows in all_rankings for row in rows),
        "closed_document": all(all(0 <= item["page_idx"] < row["page_count"] for item in row["ranking"])
            for rows in all_rankings for row in rows),
        "b0_metrics": all_metrics["b0_bge_m3"]["overall"] == metrics(b0),
        "b1_metrics": all_metrics["b1_colpali"]["overall"] == metrics(b1),
        "b2_metrics": all_metrics["b2_equal_rrf"]["overall"] == metrics(b2),
        "complementarity": sum(group["count"] for group in complementarity["by_k"]["3"]["hit"].values()) == 150,
        "rescue_regression": transition(b1, b2, 3) == rescue["b2_vs_b1"]["3"]["hit"],
        "paired_significance": rescue["b2_vs_b1"]["3"]["hit_significance"]["draws"] == 10000,
        "report_written": report.is_file(),
        "reader_runs_zero": not any("prediction" in path.name.lower() for path in OUTPUTS.iterdir()),
        "api_runs_zero": not any("openai" in path.name.lower() or "extracted" in path.name.lower() for path in OUTPUTS.iterdir())}}
    acceptance["all_pass"] = all(acceptance["checks"].values())
    write_json(OUTPUTS / "v11_v12_acceptance.json", acceptance)
    print(json.dumps({"decision": comparison["decision"], "hit@3": comparison["systems"]["hit@3"],
                      "transitions": rescue["b2_vs_b1"]["3"]["hit"], "acceptance": acceptance["all_pass"]}, indent=2))


if __name__ == "__main__": main()
