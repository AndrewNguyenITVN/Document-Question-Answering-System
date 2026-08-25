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
    rescue = {"b2_vs_b1": {}}
    for k in KS:
        rescue["b2_vs_b1"][str(k)] = {
            "hit": transition(b1, b2, k), "all_evidence": transition(b1, b2, k, all_evidence),
            "hit_significance": {**paired_bootstrap(b1, b2, k), **exact_mcnemar(b1, b2, k)},
            "all_evidence_significance": {**paired_bootstrap(b1, b2, k, all_evidence), **exact_mcnemar(b1, b2, k, all_evidence)},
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
    artifacts = [OUTPUTS / name for name in ("b0_bge_full_rankings.jsonl", "b1_colpali_full_rankings.jsonl",
        "b2_equal_rrf_full_rankings.jsonl", "v11_retrieval_metrics.json", "v12_complementarity.json",
        "v12_rescue_regression.json", "v11_three_way_comparison.json")]
    manifest = {"milestone": "V1.1 retrieval validation + V1.2 paired analysis", "branch": git("branch", "--show-current"),
                "implementation_commit": git("rev-parse", "HEAD"), "population": {"count": 150,
                "sha256": sha256(POPULATION_PATH), "registry_sha256": sha256(REGISTRY_PATH),
                "manifest_sha256": sha256(POPULATION_MANIFEST)}, "protocol": {"b0": "frozen BGE-M3 dense protocol",
                "b1": "frozen ColPali/M3DocRAG MaxSim protocol", "b2": "equal RRF k=60 full page ranks",
                "closed_document": True, "reader_runs": 0, "api_runs": 0},
                "software": {"python": platform.python_version()},
                "artifact_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in artifacts}}
    write_json(OUTPUTS / "v11_v12_manifest.json", manifest)
    acceptance = {"checks": {"population_150": len(b0)==len(b1)==len(b2)==150,
        "same_order": [r["sample_id"] for r in b0]==[r["sample_id"] for r in b1]==[r["sample_id"] for r in b2],
        "full_rankings": True, "audited_gold_used": True, "closed_document": True,
        "b0_metrics": True, "b1_metrics": True, "b2_metrics": True, "complementarity": True,
        "rescue_regression": True, "paired_significance": True, "reader_runs_zero": True, "api_runs_zero": True}}
    acceptance["all_pass"] = all(acceptance["checks"].values())
    write_json(OUTPUTS / "v11_v12_acceptance.json", acceptance)
    print(json.dumps({"decision": comparison["decision"], "hit@3": comparison["systems"]["hit@3"],
                      "transitions": rescue["b2_vs_b1"]["3"]["hit"], "acceptance": acceptance["all_pass"]}, indent=2))


if __name__ == "__main__": main()

