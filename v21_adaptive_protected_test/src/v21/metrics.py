from __future__ import annotations

import statistics
from collections import Counter


def values(selected_pages: list[int], gold_pages: list[int]) -> dict:
    gold, selected = set(gold_pages), set(selected_pages)
    overlap = gold & selected
    return {"hit": float(bool(overlap)), "recall": len(overlap) / len(gold),
            "all_evidence": float(gold <= selected)}


def is_category(row: dict, name: str) -> bool:
    sources = " ".join(row.get("evidence_sources", [])).lower()
    gold = row["audited_gold_pages"]
    if name == "single_page": return len(gold) == 1
    if name == "cross_page": return len(gold) > 1
    if name == "text_layout": return "text" in sources or "layout" in sources
    if name == "table": return "table" in sources
    if name == "chart_figure": return "chart" in sources or "figure" in sources
    if name == "text_bearing": return bool(row["text_available"])
    if name == "no_extractable_text": return not row["text_available"]
    raise KeyError(name)


def summarize(rows: list[dict]) -> dict:
    metrics = [values(row["selected_pages"], row["audited_gold_pages"]) for row in rows]
    page_counts = [len(row["selected_pages"]) for row in rows]
    actions = Counter(row["action"] for row in rows)
    n = len(rows)
    return {"samples": n,
            "hit@selected": statistics.fmean(x["hit"] for x in metrics) if n else 0.0,
            "recall@selected": statistics.fmean(x["recall"] for x in metrics) if n else 0.0,
            "all_evidence_recall@selected": statistics.fmean(x["all_evidence"] for x in metrics) if n else 0.0,
            "average_pages": statistics.fmean(page_counts) if n else 0.0,
            "median_pages": statistics.median(page_counts) if n else 0.0,
            "three_page_rate": sum(x == 3 for x in page_counts) / n if n else 0.0,
            "five_page_rate": sum(x == 5 for x in page_counts) / n if n else 0.0,
            "action_distribution": {action: {"count": actions[action], "rate": actions[action] / n if n else 0.0}
                                    for action in ("STOP", "VISUAL_EXPAND", "TEXT_EXPAND")}}


def full_summary(rows: list[dict]) -> dict:
    categories = ("single_page", "cross_page", "text_layout", "table", "chart_figure",
                  "text_bearing", "no_extractable_text")
    return {"overall": summarize(rows),
            "subgroups": {name: summarize([row for row in rows if is_category(row, name)]) for name in categories}}
