from __future__ import annotations


def retrieval_metrics(rows: list[dict], ks: tuple[int, ...] = (1, 3, 5)) -> dict:
    answerable = [row for row in rows if row.get("gold_pages")]
    metrics: dict[str, float | int] = {
        "total_samples": len(rows),
        "answerable_samples_evaluated": len(answerable),
        "unanswerable_samples_excluded": len(rows) - len(answerable),
    }
    if not answerable:
        for k in ks:
            metrics[f"hit@{k}"] = 0.0
            metrics[f"recall@{k}"] = 0.0
        return metrics
    for k in ks:
        hits, recalls, all_evidence = [], [], []
        for row in answerable:
            gold = set(row["gold_pages"])
            retrieved = set(row["retrieved_pages"][:k])
            hits.append(float(bool(gold & retrieved)))
            recalls.append(len(gold & retrieved) / len(gold))
            all_evidence.append(float(gold <= retrieved))
        metrics[f"hit@{k}"] = sum(hits) / len(hits)
        metrics[f"recall@{k}"] = sum(recalls) / len(recalls)
        metrics[f"all_evidence_recall@{k}"] = sum(all_evidence) / len(all_evidence)
    reciprocal = []
    for row in answerable:
        gold = set(row["gold_pages"])
        rank = next((i for i, page in enumerate(row["retrieved_pages"], 1) if page in gold), None)
        reciprocal.append(0.0 if rank is None else 1.0 / rank)
    metrics["mrr"] = sum(reciprocal) / len(reciprocal)
    return metrics

