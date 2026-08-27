from __future__ import annotations

import statistics


def value(gold_pages: list[int], retrieved_pages: list[int], metric: str, k: int) -> float:
    gold = set(gold_pages)
    if not gold:
        raise ValueError("Answerable retrieval metric requires gold pages")
    got = set(retrieved_pages[:k])
    overlap = gold & got
    if metric == "hit":
        return float(bool(overlap))
    if metric == "recall":
        return len(overlap) / len(gold)
    if metric == "all_evidence":
        return float(gold <= got)
    raise KeyError(metric)


def metric_set(rows: list[dict], budget: int) -> dict:
    result = {"samples": len(rows), "selected_page_budget": budget}
    for k in (1, 3, 5):
        for metric in ("hit", "recall", "all_evidence"):
            name = f"{metric}@{k}" if metric != "all_evidence" else f"all_evidence_recall@{k}"
            if k > budget:
                result[name] = None
            else:
                values = [value(row["gold_pages"], row["retrieved_pages"], metric, k) for row in rows]
                result[name] = statistics.fmean(values) if values else None
    reciprocal = []
    for row in rows:
        gold = set(row["gold_pages"])
        rank = next((rank for rank, page in enumerate(row["retrieved_pages"][:budget], 1) if page in gold), None)
        reciprocal.append(0.0 if rank is None else 1.0 / rank)
    result[f"mrr@{budget}"] = statistics.fmean(reciprocal) if reciprocal else None
    if budget == 5:
        result["mrr@5"] = result["mrr@5"]
    return result


def in_category(row: dict, category: str) -> bool:
    return category in row["category_tags"]


def with_categories(rows: list[dict], budget: int) -> dict:
    names = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
    return {
        "overall": metric_set(rows, budget),
        "categories": {name: metric_set([row for row in rows if in_category(row, name)], budget) for name in names},
    }

