from __future__ import annotations

import statistics


def retrieval_metrics(rows: list[dict], ks: tuple[int, ...] = (1, 3, 5)) -> dict:
    answerable = [row for row in rows if row.get("audited_gold_pages")]
    metrics: dict[str, float | int] = {
        "total_samples": len(rows),
        "answerable_samples_evaluated": len(answerable),
    }
    for k in ks:
        hits, recalls, all_evidence = [], [], []
        for row in answerable:
            gold = set(row["audited_gold_pages"])
            retrieved = set(row["retrieved_pages"][:k])
            overlap = gold & retrieved
            hits.append(float(bool(overlap)))
            recalls.append(len(overlap) / len(gold))
            all_evidence.append(float(gold <= retrieved))
        metrics[f"hit@{k}"] = statistics.fmean(hits) if hits else 0.0
        metrics[f"recall@{k}"] = statistics.fmean(recalls) if recalls else 0.0
        metrics[f"all_evidence_recall@{k}"] = statistics.fmean(all_evidence) if all_evidence else 0.0
    # Frozen B0/B1 artifacts compute MRR over the saved top-5 retrieval list.
    # Keep that cutoff even though B2 has full rankings available.
    mrr_cutoff = max(ks)
    reciprocal = []
    for row in answerable:
        gold = set(row["audited_gold_pages"])
        rank = next(
            (rank for rank, page in enumerate(row["retrieved_pages"][:mrr_cutoff], 1) if page in gold),
            None,
        )
        reciprocal.append(0.0 if rank is None else 1.0 / rank)
    metrics["mrr"] = statistics.fmean(reciprocal) if reciprocal else 0.0
    metrics["mrr_cutoff"] = mrr_cutoff
    return metrics


def in_category(row: dict, category: str) -> bool:
    pages = row["audited_gold_pages"]
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if category == "single_page":
        return len(pages) == 1
    if category == "cross_page":
        return len(pages) > 1
    if category == "text_layout":
        return "text" in sources or "layout" in sources
    if category == "table":
        return "table" in sources
    if category == "chart_figure":
        return "chart" in sources or "figure" in sources
    raise KeyError(category)


def metrics_with_categories(rows: list[dict]) -> dict:
    categories = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
    return {
        "overall": retrieval_metrics(rows),
        "categories": {
            category: retrieval_metrics([row for row in rows if in_category(row, category)])
            for category in categories
        },
    }
