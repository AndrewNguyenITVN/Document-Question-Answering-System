from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict


def paired_bootstrap(old: list[float], new: list[float], draws: int, seed: int) -> dict:
    if len(old) != len(new) or not old:
        raise ValueError("Aligned nonempty pairs required")
    deltas = [right - left for left, right in zip(old, new)]
    rng = random.Random(seed)
    samples = [statistics.fmean(deltas[rng.randrange(len(deltas))] for _ in deltas) for _ in range(draws)]
    samples.sort()
    return {"delta": statistics.fmean(deltas), "bootstrap_95_ci": [samples[int(.025 * draws)], samples[int(.975 * draws)]],
            "draws": draws, "seed": seed}


def exact_mcnemar(old: list[float], new: list[float]) -> dict:
    if any(value not in (0.0, 1.0) for value in old + new):
        raise ValueError("McNemar requires binary values")
    rescue = sum(a == 0 and b == 1 for a, b in zip(old, new))
    regression = sum(a == 1 and b == 0 for a, b in zip(old, new))
    discordant = rescue + regression
    if discordant == 0:
        p = 1.0
    else:
        tail = sum(math.comb(discordant, i) for i in range(min(rescue, regression) + 1)) / 2**discordant
        p = min(1.0, 2 * tail)
    return {"rescue": rescue, "regression": regression, "discordant": discordant, "exact_two_sided_p": p}


def cluster_bootstrap(doc_ids: list[str], old: list[float], new: list[float], draws: int, seed: int) -> dict:
    if not (len(doc_ids) == len(old) == len(new)) or not old:
        raise ValueError("Aligned cluster pairs required")
    groups = defaultdict(list)
    for index, doc_id in enumerate(doc_ids):
        groups[doc_id].append(index)
    documents = sorted(groups)
    rng = random.Random(seed)
    samples = []
    for _ in range(draws):
        selected = [rng.choice(documents) for _ in documents]
        indices = [index for doc in selected for index in groups[doc]]
        samples.append(statistics.fmean(new[i] - old[i] for i in indices))
    samples.sort()
    return {"delta": statistics.fmean(b - a for a, b in zip(old, new)),
            "cluster_bootstrap_95_ci": [samples[int(.025 * draws)], samples[int(.975 * draws)]],
            "clusters": len(documents), "draws": draws, "seed": seed}
