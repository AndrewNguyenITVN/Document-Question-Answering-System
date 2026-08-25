from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict


def transition_details(reference: list[dict], candidate: list[dict], metric: str, k: int) -> dict:
    from .metrics import sample_value
    rescue, regression, unchanged = [], [], []
    for old, new in zip(reference, candidate):
        before, after = sample_value(old, metric, k), sample_value(new, metric, k)
        detail = {"sample_id": old["sample_id"], "doc_id": old["doc_id"], "question": old["question"],
                  "gold_pages": old["audited_gold_pages"], "colpali_top5": old.get("colpali_top5", old["retrieved_pages"][:5]),
                  "bge_top5": new.get("bge_top5", []), "p1_top5": new["retrieved_pages"][:5]}
        if before == 0.0 and after == 1.0: rescue.append(detail)
        elif before == 1.0 and after == 0.0: regression.append(detail)
        else: unchanged.append(old["sample_id"])
    return {"rescue_count": len(rescue), "regression_count": len(regression),
            "net": len(rescue) - len(regression), "rescues": rescue,
            "regressions": regression, "unchanged_count": len(unchanged)}


def paired_bootstrap(old_values: list[float], new_values: list[float], draws: int, seed: int) -> dict:
    if len(old_values) != len(new_values) or not old_values:
        raise ValueError("Paired bootstrap requires nonempty aligned values")
    delta = [new - old for old, new in zip(old_values, new_values)]
    rng = random.Random(seed)
    samples = [statistics.fmean(delta[rng.randrange(len(delta))] for _ in delta) for _ in range(draws)]
    samples.sort()
    return {"delta": statistics.fmean(delta), "bootstrap_95_ci":
            [samples[int(0.025 * draws)], samples[int(0.975 * draws)]], "draws": draws, "seed": seed}


def exact_mcnemar(old_values: list[float], new_values: list[float]) -> dict:
    if any(value not in (0.0, 1.0) for value in old_values + new_values):
        raise ValueError("McNemar requires binary paired outcomes")
    rescue = sum(old == 0.0 and new == 1.0 for old, new in zip(old_values, new_values))
    regression = sum(old == 1.0 and new == 0.0 for old, new in zip(old_values, new_values))
    n = rescue + regression
    if n == 0:
        p = 1.0
    else:
        tail = sum(math.comb(n, i) for i in range(min(rescue, regression) + 1)) / (2 ** n)
        p = min(1.0, 2 * tail)
    return {"rescue": rescue, "regression": regression, "discordant": n, "exact_two_sided_p": p}


def cluster_bootstrap(rows_old: list[dict], rows_new: list[dict], values_old: list[float], values_new: list[float],
                      draws: int, seed: int) -> dict:
    grouped = defaultdict(list)
    for index, (old, new) in enumerate(zip(rows_old, rows_new)):
        if old["doc_id"] != new["doc_id"]: raise ValueError("Document alignment mismatch")
        grouped[old["doc_id"]].append(index)
    docs = sorted(grouped)
    rng = random.Random(seed); boot = []
    for _ in range(draws):
        sampled = [rng.choice(docs) for _ in docs]
        indices = [index for doc in sampled for index in grouped[doc]]
        boot.append(statistics.fmean(values_new[i] - values_old[i] for i in indices))
    boot.sort()
    return {"delta": statistics.fmean(n - o for o, n in zip(values_old, values_new)),
            "cluster_bootstrap_95_ci": [boot[int(.025 * draws)], boot[int(.975 * draws)]],
            "clusters": len(docs), "draws": draws, "seed": seed}

