from __future__ import annotations

import json
from pathlib import Path

from .io_utils import read_jsonl, write_json
from .metrics import category_for, metrics_with_categories, retrieval_metrics


METRIC_KEYS = (
    "hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5",
    "all_evidence_recall@1", "all_evidence_recall@3", "all_evidence_recall@5", "mrr",
)


def _classify(gold: set[int], first: list[int], second: list[int], k: int, all_evidence: bool = False) -> tuple[bool, bool]:
    first_set, second_set = set(first[:k]), set(second[:k])
    if all_evidence:
        return gold <= first_set, gold <= second_set
    return bool(gold & first_set), bool(gold & second_set)


def controlled_compare(
    b0_path: Path,
    b1_path: Path,
    registry_path: Path,
    frozen_metrics_path: Path,
    comparison_output: Path,
    complementarity_output: Path,
) -> tuple[dict, dict]:
    b0_rows = read_jsonl(b0_path)
    b1_rows = read_jsonl(b1_path)
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    frozen = json.loads(frozen_metrics_path.read_text(encoding="utf-8"))["retrieval"]
    eligible_ids = [
        sid for sid, audit in registry["samples"].items()
        if audit.get("include_in_retrieval_metrics", False) and audit.get("resolved_pages")
    ]
    b0_by_id = {row["sample_id"]: row for row in b0_rows}
    b1_by_id = {row["sample_id"]: row for row in b1_rows}
    if len(b0_rows) != len(b0_by_id) or set(b0_by_id) != set(eligible_ids):
        raise ValueError("B0 population does not exactly equal frozen audited population")
    if not set(eligible_ids) <= set(b1_by_id):
        raise ValueError("B1 population does not contain the complete audited population")
    controlled_b1 = []
    for sid in eligible_ids:
        audit = registry["samples"][sid]
        b0, b1 = b0_by_id[sid], b1_by_id[sid]
        if b0["doc_id"] != audit["doc_id"] or b1["doc_id"] != audit["doc_id"]:
            raise ValueError(f"Document mismatch for {sid}")
        if b0["raw_gold_pages"] != audit["raw_pages"] or b0["audited_gold_pages"] != audit["resolved_pages"]:
            raise ValueError(f"Gold-page audit mismatch for {sid}")
        controlled_b1.append({
            **b1,
            "audited_gold_pages": list(audit["resolved_pages"]),
        })
    b0_metrics = metrics_with_categories([b0_by_id[sid] for sid in eligible_ids])
    b1_metrics = metrics_with_categories(controlled_b1)
    for key in METRIC_KEYS:
        if abs(float(b1_metrics["overall"][key]) - float(frozen[key])) > 1e-12:
            raise ValueError(f"Recomputed B1 {key} differs from frozen artifact")
    comparison = {
        "status": "controlled_same_population_same_audited_gold_same_metrics",
        "population": {"samples": len(eligible_ids), "sample_ids": eligible_ids},
        "overall": {
            key: {
                "b0_bge_m3": b0_metrics["overall"][key],
                "b1_colpali": b1_metrics["overall"][key],
                "delta_b0_minus_b1": b0_metrics["overall"][key] - b1_metrics["overall"][key],
            }
            for key in METRIC_KEYS
        },
        "categories": {},
    }
    for category in b0_metrics["categories"]:
        comparison["categories"][category] = {
            "samples": b0_metrics["categories"][category]["total_samples"],
            "b0_bge_m3": b0_metrics["categories"][category],
            "b1_colpali": b1_metrics["categories"][category],
        }

    def partition(ids: list[str], all_evidence: bool = False) -> dict:
        groups = {"both_hit": [], "bge_only_hit": [], "colpali_only_hit": [], "both_miss": []}
        for sid in ids:
            gold = set(registry["samples"][sid]["resolved_pages"])
            bge, colpali = _classify(gold, b0_by_id[sid]["retrieved_pages"], b1_by_id[sid]["retrieved_pages"], 3, all_evidence)
            key = "both_hit" if bge and colpali else "bge_only_hit" if bge else "colpali_only_hit" if colpali else "both_miss"
            groups[key].append(sid)
        return {key: {"count": len(ids_), "rate": len(ids_) / len(ids) if ids else 0.0, "sample_ids": ids_} for key, ids_ in groups.items()}

    category_partitions = {}
    for category in ("cross_page", "text_layout", "table", "chart_figure"):
        ids = [sid for sid in eligible_ids if category_for(b0_by_id[sid], category)]
        category_partitions[category] = {"samples": len(ids), "hit_at_3": partition(ids)}
    details = []
    for sid in eligible_ids:
        audit = registry["samples"][sid]
        gold = set(audit["resolved_pages"])
        bge_hit, colpali_hit = _classify(gold, b0_by_id[sid]["retrieved_pages"], b1_by_id[sid]["retrieved_pages"], 3)
        details.append({
            "sample_id": sid,
            "doc_id": audit["doc_id"],
            "question": b0_by_id[sid]["question"],
            "audited_gold_pages": audit["resolved_pages"],
            "gold_page_count": len(audit["resolved_pages"]),
            "single_or_cross_page": "single_page" if len(audit["resolved_pages"]) == 1 else "cross_page",
            "evidence_sources": b0_by_id[sid]["evidence_sources"],
            "bge_top3": b0_by_id[sid]["retrieved_pages"][:3],
            "colpali_top3": b1_by_id[sid]["retrieved_pages"][:3],
            "bge_hit_at_3": bge_hit,
            "colpali_hit_at_3": colpali_hit,
        })
    hit_partition = partition(eligible_ids)
    all_partition = partition(eligible_ids, all_evidence=True)
    bge_only_count = hit_partition["bge_only_hit"]["count"]
    colpali_only_count = hit_partition["colpali_only_hit"]["count"]
    if bge_only_count >= 2 and colpali_only_count >= 2:
        decision = "BGE_AND_COLPALI_COMPLEMENTARY"
    elif b0_metrics["overall"]["hit@3"] > b1_metrics["overall"]["hit@3"] and colpali_only_count <= 1:
        decision = "BGE_DOMINATES_COLPALI"
    else:
        decision = "COLPALI_DOMINATES_BGE"
    complementarity = {
        "population": len(eligible_ids),
        "decision": decision,
        "decision_rule": "Complementary when each retriever has at least two exclusive Hit@3 successes; otherwise choose dominance only when the stronger Hit@3 retriever leaves at most one exclusive success to the other.",
        "hit_at_3": hit_partition,
        "all_evidence_at_3": all_partition,
        "categories": category_partitions,
        "details": details,
    }
    write_json(comparison_output, comparison)
    write_json(complementarity_output, complementarity)
    return comparison, complementarity


def qualitative_examples(b0_path: Path, b1_path: Path, complementarity: dict, per_group: int = 2) -> list[dict]:
    b0 = {row["sample_id"]: row for row in read_jsonl(b0_path)}
    b1 = {row["sample_id"]: row for row in read_jsonl(b1_path)}
    selected = []
    labels = {
        "both_hit": "Both retrievers recover at least one audited evidence page.",
        "bge_only_hit": "Dense text retrieval recovers evidence missed by visual retrieval at top-3.",
        "colpali_only_hit": "Visual retrieval recovers evidence missed by dense text retrieval at top-3.",
        "both_miss": "Neither retriever recovers audited evidence at top-3.",
    }
    for group in ("bge_only_hit", "colpali_only_hit", "both_miss", "both_hit"):
        for sid in complementarity["hit_at_3"][group]["sample_ids"][:per_group]:
            selected.append({
                "group": group,
                "sample_id": sid,
                "question": b0[sid]["question"],
                "gold_pages": b0[sid]["audited_gold_pages"],
                "evidence_sources": b0[sid]["evidence_sources"],
                "bge_top5": b0[sid]["retrieved_pages"][:5],
                "bge_best_chunk_texts": [item["best_chunk_text"] for item in b0[sid]["top_pages"][:5]],
                "colpali_top5": b1[sid]["retrieved_pages"][:5],
                "interpretation": labels[group],
            })
    return selected
