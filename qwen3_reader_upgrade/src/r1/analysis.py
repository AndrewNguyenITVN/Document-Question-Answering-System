from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict

from .config import EXTRACTED, OLD_C3_EXTRACTED, OLD_C4_EXTRACTED, OUTPUTS, POPULATION, preregistered
from .evaluator import _score_answer
from .io_utils import read_json, read_jsonl, write_json

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")


def aggregate(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(row["official_score"] for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row["api_extracted_answer"] != "Not answerable"]
    numerator = sum(row["official_score"] for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def _old(path, system: str) -> list[dict]:
    pop = read_json(POPULATION)
    rows = read_jsonl(path)
    if len(rows) != 150:
        raise RuntimeError(f"Frozen old {system} population incomplete")
    out = []
    for source, meta in zip(rows, pop):
        if source["sample_id"] != meta["sample_id"]:
            raise RuntimeError("Frozen old score population mismatch")
        score = _score_answer(meta["answer"], source["api_extracted_answer"], meta["answer_format"])
        out.append({**source, "gold_answer": meta["answer"], "answer_format": meta["answer_format"], "category_tags": meta["category_tags"], "official_score": score})
    return out


def _subgroups(rows: list[dict]) -> dict:
    return {category: aggregate([row for row in rows if category in row["category_tags"]]) for category in CATEGORIES}


def _bootstrap(reference: list[dict], candidate: list[dict], metric: str, seed: int, draws: int, cluster: bool = False) -> dict:
    rng = random.Random(seed)
    indices = list(range(len(reference)))
    def delta(sample):
        return aggregate([candidate[i] for i in sample])[metric] - aggregate([reference[i] for i in sample])[metric]
    values = []
    clusters = None
    if cluster:
        groups = defaultdict(list)
        for index, row in enumerate(reference):
            groups[row["doc_id"]].append(index)
        docs = sorted(groups)
        clusters = len(docs)
        for _ in range(draws):
            sample = [i for _j in docs for i in groups[docs[rng.randrange(len(docs))]]]
            values.append(delta(sample))
    else:
        for _ in range(draws):
            values.append(delta([indices[rng.randrange(len(indices))] for _ in indices]))
    values.sort()
    return {"delta": delta(indices), "ci95": [values[int(0.025 * draws)], values[int(0.975 * draws)]], "draws": draws, "seed": seed, "clusters": clusters}


def _mcnemar(reference: list[dict], candidate: list[dict]) -> dict:
    rescue = sum(a["official_score"] == 0 and b["official_score"] > 0 for a, b in zip(reference, candidate))
    regression = sum(a["official_score"] > 0 and b["official_score"] == 0 for a, b in zip(reference, candidate))
    discordant = rescue + regression
    p = 1.0 if discordant == 0 else min(1.0, 2 * sum(math.comb(discordant, i) for i in range(min(rescue, regression) + 1)) / 2**discordant)
    return {"rescue": rescue, "regression": regression, "discordant": discordant, "exact_two_sided_p": p}


def _resource(rows: list[dict]) -> dict:
    if not rows:
        return {"status": "HARDWARE_INFEASIBLE", "n": 0}
    latencies = sorted(row["latency_ms"] for row in rows)
    return {
        "status": "COMPLETE",
        "n": len(rows),
        "mean_latency_ms": statistics.fmean(latencies),
        "median_latency_ms": statistics.median(latencies),
        "p95_latency_ms": latencies[math.ceil(0.95 * len(latencies)) - 1],
        "max_latency_ms": max(latencies),
        "peak_cuda_allocated_mb": max(row["cuda_telemetry"]["max_allocated_mb"] for row in rows),
        "peak_cuda_reserved_mb": max(row["cuda_telemetry"]["max_reserved_mb"] for row in rows),
        "peak_cpu_rss_mb": max(row["cpu_peak_rss_mb"] for row in rows),
        "oom": sum(row.get("oom", False) for row in rows),
        "failures": sum(row["status"] != "completed" for row in rows),
        "generated_tokens_total": sum(row["generation_tokens"] for row in rows),
        "generated_tokens_mean": statistics.fmean(row["generation_tokens"] for row in rows),
        "cpu_offload": any(row["reader_environment"]["cpu_offload"] for row in rows),
        "device_maps": list({str(row["reader_environment"]["hf_device_map"]) for row in rows}),
    }


def analyze() -> dict:
    cfg = preregistered()
    new_all = read_jsonl(EXTRACTED)
    new = {system: [row for row in new_all if row["system"] == system] for system in ("C3", "C4")}
    if len(new["C3"]) != 150:
        raise RuntimeError("Qwen3 C3 extraction incomplete")
    old = {"C3": _old(OLD_C3_EXTRACTED, "C3"), "C4": _old(OLD_C4_EXTRACTED, "C4")}
    for system in ("C3", "C4"):
        if new[system] and [r["sample_id"] for r in new[system]] != [r["sample_id"] for r in old[system]]:
            raise RuntimeError(f"{system} paired sample IDs differ")
    metrics = {
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY",
        "old_qwen2_5_3b": {system: aggregate(old[system]) for system in ("C3", "C4")},
        "new_qwen3_8b": {system: aggregate(new[system]) for system in ("C3", "C4")},
    }
    write_json(OUTPUTS / "qwen3_metrics.json", metrics)
    subgroup = {
        "old_qwen2_5_3b": {system: _subgroups(old[system]) for system in ("C3", "C4")},
        "new_qwen3_8b": {system: _subgroups(new[system]) for system in ("C3", "C4")},
    }
    write_json(OUTPUTS / "qwen3_subgroup_metrics.json", subgroup)
    stats_cfg = cfg["statistics"]
    comparisons = {"Qwen3_C3_minus_old_C3": (old["C3"], new["C3"])}
    if new["C4"]:
        comparisons["Qwen3_C4_minus_Qwen3_C3"] = (new["C3"], new["C4"])
    statistics_out = {"scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY", "comparisons": {}}
    for name, (reference, candidate) in comparisons.items():
        statistics_out["comparisons"][name] = {
            "paired_bootstrap": {metric: _bootstrap(reference, candidate, metric, stats_cfg["paired_seed"], stats_cfg["draws"]) for metric in ("acc", "f1")},
            "document_cluster_bootstrap": {metric: _bootstrap(reference, candidate, metric, stats_cfg["document_cluster_seed"], stats_cfg["draws"], True) for metric in ("acc", "f1")},
            "mcnemar": _mcnemar(reference, candidate),
        }
    write_json(OUTPUTS / "qwen3_paired_statistics.json", statistics_out)
    resources = {system: _resource(new[system]) for system in ("C3", "C4")}
    resources["hardware_scope"] = "tested RTX 3060 12GB / Windows WDDM only; CUDA allocator telemetry is not physical dedicated VRAM"
    write_json(OUTPUTS / "qwen3_resource_telemetry.json", resources)
    return {"metrics": metrics, "subgroups": subgroup, "statistics": statistics_out, "resources": resources}

