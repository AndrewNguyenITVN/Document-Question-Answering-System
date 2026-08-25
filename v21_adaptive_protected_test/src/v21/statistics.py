from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict


def paired_bootstrap(reference: list[float], candidate: list[float], draws: int, seed: int) -> dict:
    if len(reference) != len(candidate) or not reference:
        raise ValueError("Aligned nonempty pairs required")
    deltas = [new - old for old, new in zip(reference, candidate)]
    rng = random.Random(seed)
    boot = [statistics.fmean(deltas[rng.randrange(len(deltas))] for _ in deltas) for _ in range(draws)]
    boot.sort()
    return {"delta": statistics.fmean(deltas), "bootstrap_95_ci": [boot[int(.025 * draws)], boot[int(.975 * draws)]],
            "draws": draws, "seed": seed}


def exact_mcnemar(reference: list[float], candidate: list[float]) -> dict:
    if any(x not in (0.0, 1.0) for x in reference + candidate):
        raise ValueError("Binary inputs required")
    rescue = sum(a == 0 and b == 1 for a, b in zip(reference, candidate))
    regression = sum(a == 1 and b == 0 for a, b in zip(reference, candidate))
    n = rescue + regression
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(rescue, regression) + 1)) / 2**n)
    return {"rescue": rescue, "regression": regression, "discordant": n, "exact_two_sided_p": p}


def cluster_bootstrap(doc_ids: list[str], reference: list[float], candidate: list[float], draws: int, seed: int) -> dict:
    grouped = defaultdict(list)
    for index, doc_id in enumerate(doc_ids): grouped[doc_id].append(index)
    docs = sorted(grouped); rng = random.Random(seed); boot = []
    for _ in range(draws):
        indices = [i for _ in docs for i in grouped[rng.choice(docs)]]
        boot.append(statistics.fmean(candidate[i] - reference[i] for i in indices))
    boot.sort()
    return {"delta": statistics.fmean(b - a for a, b in zip(reference, candidate)),
            "cluster_bootstrap_95_ci": [boot[int(.025 * draws)], boot[int(.975 * draws)]],
            "clusters": len(docs), "draws": draws, "seed": seed}
