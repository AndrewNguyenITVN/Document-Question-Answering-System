from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict

from .config import CATEGORIES, OUTPUTS, R1_EXTRACTED, R21_PREREGISTERED
from .evaluator import EXTRACTED
from .io_utils import read_json, read_jsonl, write_json


def aggregate(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(float(row["official_score"]) for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row["api_extracted_answer"] != "Not answerable"]
    numerator = sum(float(row["official_score"]) for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def _bootstrap(reference: list[dict], candidate: list[dict], metric: str, seed: int, draws: int, cluster: bool = False) -> dict:
    rng = random.Random(seed)
    indices = list(range(len(reference)))

    def delta(sample: list[int]) -> float:
        return aggregate([candidate[i] for i in sample])[metric] - aggregate([reference[i] for i in sample])[metric]

    values: list[float] = []
    clusters = None
    if cluster:
        groups: dict[str, list[int]] = defaultdict(list)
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
    return {
        "delta": delta(indices),
        "ci95": [values[int(0.025 * draws)], values[int(0.975 * draws)]],
        "draws": draws,
        "seed": seed,
        "clusters": clusters,
    }


def _mcnemar(reference: list[dict], candidate: list[dict]) -> dict:
    rescue = sum(a["official_score"] == 0 and b["official_score"] > 0 for a, b in zip(reference, candidate))
    regression = sum(a["official_score"] > 0 and b["official_score"] == 0 for a, b in zip(reference, candidate))
    discordant = rescue + regression
    p = 1.0 if discordant == 0 else min(1.0, 2 * sum(math.comb(discordant, i) for i in range(min(rescue, regression) + 1)) / 2**discordant)
    return {"rescue": rescue, "regression": regression, "discordant": discordant, "exact_two_sided_p": p}


def analyze_r21() -> dict:
    prereg = read_json(R21_PREREGISTERED)
    oracle = read_jsonl(EXTRACTED)
    c3 = [row for row in read_jsonl(R1_EXTRACTED) if row["system"] == "C3"]
    if len(oracle) != 150 or len(c3) != 150:
        raise RuntimeError("R2.1 analysis population incomplete")
    if [row["sample_id"] for row in oracle] != [row["sample_id"] for row in c3]:
        raise RuntimeError("Oracle/C3 paired order mismatch")

    c3_metrics = aggregate(c3)
    oracle_metrics = aggregate(oracle)
    failures = [row for row in oracle if row["official_score"] == 0]
    metrics = {
        "schema_version": 1,
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC / READER-CONDITIONED GOLD-PAGE ORACLE",
        "terminology": "Qwen3 Oracle under exact audited gold evidence pages",
        "qwen3_c3": c3_metrics,
        "qwen3_gold_page_oracle": oracle_metrics,
        "oracle_minus_c3": {
            "acc": oracle_metrics["acc"] - c3_metrics["acc"],
            "f1": oracle_metrics["f1"] - c3_metrics["f1"],
        },
        "oracle_score_zero_failures": {"count": len(failures), "percentage": len(failures) / len(oracle)},
    }
    write_json(OUTPUTS / "qwen3_oracle_metrics.json", metrics)

    subgroup = {
        "categories_overlap": True,
        "significance_tests": False,
        "descriptive_only": True,
        "by_category": {},
    }
    for category in CATEGORIES:
        ref = [row for row in c3 if category in row["category_tags"]]
        cand = [row for row in oracle if category in row["category_tags"]]
        if [row["sample_id"] for row in ref] != [row["sample_id"] for row in cand]:
            raise RuntimeError(f"Subgroup pair mismatch: {category}")
        ref_metrics, cand_metrics = aggregate(ref), aggregate(cand)
        subgroup["by_category"][category] = {
            "qwen3_c3": ref_metrics,
            "qwen3_gold_page_oracle": cand_metrics,
            "oracle_minus_c3": {
                "acc": cand_metrics["acc"] - ref_metrics["acc"],
                "f1": cand_metrics["f1"] - ref_metrics["f1"],
            },
        }
    write_json(OUTPUTS / "qwen3_oracle_subgroups.json", subgroup)

    pagecounts: dict[str, dict] = {}
    for count in range(1, 7):
        rows = [row for row in oracle if row["gold_page_count"] == count]
        latencies = [float(row["latency_ms"]) for row in rows]
        pagecounts[str(count)] = {
            **aggregate(rows),
            "mean_latency_ms": statistics.fmean(latencies),
            "median_latency_ms": statistics.median(latencies),
            "descriptive_only": True,
            "small_n_warning": len(rows) < 10,
        }
    write_json(OUTPUTS / "qwen3_oracle_pagecount_metrics.json", {
        "scope": "descriptive only; no causal latency threshold inference",
        "by_gold_page_count": pagecounts,
    })

    stats_cfg = prereg["statistics"]
    paired = {
        "comparison": "Qwen3_gold_page_Oracle_minus_Qwen3_C3",
        "paired_bootstrap": {
            metric: _bootstrap(c3, oracle, metric, stats_cfg["paired_seed"], stats_cfg["draws"])
            for metric in ("acc", "f1")
        },
        "document_cluster_bootstrap": {
            metric: _bootstrap(c3, oracle, metric, stats_cfg["document_cluster_seed"], stats_cfg["draws"], cluster=True)
            for metric in ("acc", "f1")
        },
        "mcnemar": _mcnemar(c3, oracle),
    }
    write_json(OUTPUTS / "qwen3_oracle_paired_statistics.json", paired)

    conditioned = read_json(OUTPUTS / "r2_qwen3_c3_conditioned_metrics.json")
    joint = {
        "table": [
            {"system_condition": "Qwen3 C3 overall", **c3_metrics},
            *[
                {"system_condition": f"Qwen3 C3 {condition}", **conditioned["by_condition"][condition]}
                for condition in ("NONE", "PARTIAL", "COMPLETE")
            ],
            {"system_condition": "Qwen3 Gold-page Oracle", **oracle_metrics},
        ],
        "qwen3_c3_wrong_answer_decomposition": conditioned["wrong_answer_decomposition"],
        "qwen3_oracle_score_zero_failures": metrics["oracle_score_zero_failures"],
    }
    # Keep the joint table compact; subgroup dictionaries live in the dedicated output.
    for row in joint["table"]:
        row.pop("subgroups", None)
    write_json(OUTPUTS / "qwen3_r2_joint_decomposition.json", joint)

    latencies = [float(row["latency_ms"]) for row in oracle]
    telemetry = {
        "status": "COMPLETE",
        "logical_rows": 150,
        "mean_latency_ms": statistics.fmean(latencies),
        "median_latency_ms": statistics.median(latencies),
        "p95_latency_ms": sorted(latencies)[math.ceil(0.95 * len(latencies)) - 1],
        "max_latency_ms": max(latencies),
        "peak_cuda_allocated_mb": max(float(row["cuda_allocated_mb"]) for row in oracle),
        "peak_cuda_reserved_mb": max(float(row["cuda_reserved_mb"]) for row in oracle),
        "peak_cpu_ram_mb": max(float(row["cpu_ram_mb"]) for row in oracle),
        "generated_tokens_total": sum(int(row["generated_token_count"]) for row in oracle),
        "oom": sum(bool(row["oom"]) for row in oracle),
        "failures": sum(row["status"] != "completed" for row in oracle),
        "cpu_offload": any(bool(row["cpu_offload"]) for row in oracle),
        "device_maps": sorted({str(row["device_map"]) for row in oracle}),
        "generation_restarts": 0,
        "successful_evaluator_requests": 150,
        "api_extraction_total_tokens": sum((row.get("api_extraction_usage") or {}).get("total_tokens", 0) for row in oracle),
        "hardware_scope": "tested RTX 3060 12GB / Windows WDDM; CUDA allocator telemetry is not physical dedicated VRAM",
    }
    write_json(OUTPUTS / "qwen3_r2_resource_telemetry.json", telemetry)
    return {"metrics": metrics, "subgroups": subgroup, "pagecounts": pagecounts, "statistics": paired, "joint": joint, "telemetry": telemetry}
