from __future__ import annotations

import statistics


def sample_value(row: dict, metric: str, k: int) -> float:
    gold = set(row["audited_gold_pages"])
    got = set(row["retrieved_pages"][:k])
    overlap = gold & got
    if metric == "hit":
        return float(bool(overlap))
    if metric == "recall":
        return len(overlap) / len(gold)
    if metric == "all_evidence":
        return float(gold <= got)
    raise KeyError(metric)


def metric_set(rows: list[dict]) -> dict:
    result = {"samples": len(rows)}
    for k in (1, 3, 5):
        for metric in ("hit", "recall", "all_evidence"):
            values = [sample_value(row, metric, k) for row in rows]
            name = f"{metric}@{k}" if metric != "all_evidence" else f"all_evidence_recall@{k}"
            result[name] = statistics.fmean(values) if values else 0.0
    reciprocal = []
    for row in rows:
        gold = set(row["audited_gold_pages"])
        rank = next((rank for rank, page in enumerate(row["retrieved_pages"][:5], 1) if page in gold), None)
        reciprocal.append(0.0 if rank is None else 1.0 / rank)
    result["mrr@5"] = statistics.fmean(reciprocal) if reciprocal else 0.0
    return result


def category(row: dict, name: str) -> bool:
    sources = " ".join(row.get("evidence_sources", [])).lower()
    if name == "single_page": return len(row["audited_gold_pages"]) == 1
    if name == "cross_page": return len(row["audited_gold_pages"]) > 1
    if name == "text_layout": return "text" in sources or "layout" in sources
    if name == "table": return "table" in sources
    if name == "chart_figure": return "chart" in sources or "figure" in sources
    raise KeyError(name)


def metrics_with_categories(rows: list[dict]) -> dict:
    names = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
    return {"overall": metric_set(rows),
            "categories": {name: metric_set([row for row in rows if category(row, name)]) for name in names}}

