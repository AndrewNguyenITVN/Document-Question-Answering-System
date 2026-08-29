from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict

from .config import (
    C3_INPUTS,
    C5_INPUTS,
    CATEGORIES,
    EVALUATED,
    EVALUATED_LOCK,
    OUTPUTS,
    POPULATION,
    R1_EVALUATED,
    R1_RESOURCES,
    preregistered,
)
from .io_utils import now_utc, read_json, read_jsonl, write_json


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


def bootstrap(reference: list[dict], candidate: list[dict], metric: str, seed: int, draws: int, cluster: bool = False) -> dict:
    rng = random.Random(seed)
    indices = list(range(len(reference)))

    def delta(sample: list[int]) -> float:
        return aggregate([candidate[index] for index in sample])[metric] - aggregate([reference[index] for index in sample])[metric]

    values: list[float] = []
    clusters = None
    if cluster:
        groups: dict[str, list[int]] = defaultdict(list)
        for index, row in enumerate(reference):
            groups[row["doc_id"]].append(index)
        docs = sorted(groups)
        clusters = len(docs)
        for _ in range(draws):
            sampled_docs = [docs[rng.randrange(len(docs))] for _ in docs]
            sample = [index for doc in sampled_docs for index in groups[doc]]
            values.append(delta(sample))
    else:
        for _ in range(draws):
            values.append(delta([indices[rng.randrange(len(indices))] for _ in indices]))
    values.sort()
    return {
        "delta": delta(indices),
        "delta_percentage_points": delta(indices) * 100,
        "ci95": [values[int(0.025 * draws)], values[int(0.975 * draws)]],
        "ci95_percentage_points": [values[int(0.025 * draws)] * 100, values[int(0.975 * draws)] * 100],
        "draws": draws,
        "seed": seed,
        "clusters": clusters,
    }


def mcnemar(reference: list[dict], candidate: list[dict]) -> dict:
    rescues = [b["sample_id"] for a, b in zip(reference, candidate) if a["official_score"] == 0 and b["official_score"] > 0]
    regressions = [b["sample_id"] for a, b in zip(reference, candidate) if a["official_score"] > 0 and b["official_score"] == 0]
    both_correct = [b["sample_id"] for a, b in zip(reference, candidate) if a["official_score"] > 0 and b["official_score"] > 0]
    both_wrong = [b["sample_id"] for a, b in zip(reference, candidate) if a["official_score"] == 0 and b["official_score"] == 0]
    discordant = len(rescues) + len(regressions)
    p = 1.0 if discordant == 0 else min(
        1.0,
        2 * sum(math.comb(discordant, index) for index in range(min(len(rescues), len(regressions)) + 1)) / 2**discordant,
    )
    return {
        "rescues": len(rescues),
        "regressions": len(regressions),
        "both_correct": len(both_correct),
        "both_wrong": len(both_wrong),
        "discordant": discordant,
        "exact_two_sided_p": p,
        "sample_ids": {
            "rescues": rescues,
            "regressions": regressions,
            "both_correct": both_correct,
            "both_wrong": both_wrong,
        },
    }


def _paired_rows() -> tuple[list[dict], list[dict]]:
    if not EVALUATED_LOCK.is_file():
        raise RuntimeError("evaluated lock required before analysis")
    candidate = read_jsonl(EVALUATED)
    baseline = [row for row in read_jsonl(R1_EVALUATED) if row["system"] == "C3"]
    if len(baseline) != 150 or len(candidate) != 150:
        raise RuntimeError("paired evaluation incomplete")
    if [row["sample_id"] for row in baseline] != [row["sample_id"] for row in candidate]:
        raise RuntimeError("paired population mismatch")
    return baseline, candidate


def _pair_metrics(reference: list[dict], candidate: list[dict]) -> dict:
    a = aggregate(reference)
    b = aggregate(candidate)
    return {
        "n": len(reference),
        "C3": a,
        "DIRECT_C5": b,
        "delta": {
            "acc": b["acc"] - a["acc"],
            "f1": b["f1"] - a["f1"],
            "acc_percentage_points": (b["acc"] - a["acc"]) * 100,
            "f1_percentage_points": (b["f1"] - a["f1"]) * 100,
        },
    }


def _conditioned(reference: list[dict], candidate: list[dict]) -> dict:
    population = {row["sample_id"]: row for row in read_json(POPULATION)}
    c3_inputs = {row["sample_id"]: row for row in read_jsonl(C3_INPUTS)}
    c5_inputs = {row["sample_id"]: row for row in read_jsonl(C5_INPUTS)}
    states: dict[str, list[int]] = defaultdict(list)
    additions: dict[str, list[int]] = defaultdict(list)
    per_sample = []
    for index, row in enumerate(candidate):
        sample_id = row["sample_id"]
        gold = set(population[sample_id]["audited_evidence_pages"])
        c3_pages = set(c3_inputs[sample_id]["ordered_pages"])
        c5_pages = set(c5_inputs[sample_id]["ordered_pages"])
        covered = gold & c5_pages
        if not gold:
            state = "NOT_AVAILABLE"
        elif not covered:
            state = "NONE"
        elif gold <= c5_pages:
            state = "COMPLETE"
        else:
            state = "PARTIAL"
        added_pages = c5_pages - c3_pages
        addition = "C5_ADDS_AUDITED_EVIDENCE" if added_pages & gold else "C5_ADDS_NO_NEW_AUDITED_EVIDENCE"
        states[state].append(index)
        additions[addition].append(index)
        per_sample.append(
            {
                "sample_id": sample_id,
                "evidence_state": state,
                "page_addition_group": addition,
                "c3_pages": c3_inputs[sample_id]["ordered_pages"],
                "c5_pages": c5_inputs[sample_id]["ordered_pages"],
                "added_pages": sorted(added_pages),
                "added_audited_evidence_count": len(added_pages & gold),
            }
        )

    def summarize(groups: dict[str, list[int]]) -> dict:
        return {
            name: _pair_metrics([reference[index] for index in indices], [candidate[index] for index in indices])
            for name, indices in sorted(groups.items())
        }

    return {"conditioned_retrieval": summarize(states), "page_addition": summarize(additions), "per_sample": per_sample}


def _resource(rows: list[dict]) -> dict:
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
        "oom": sum(int(row.get("oom", False)) for row in rows),
        "cpu_offload": any(row["reader_environment"]["cpu_offload"] for row in rows),
        "failures": sum(int(row["status"] != "completed") for row in rows),
        "token_ceiling_hits": sum(int(row["token_ceiling_hit"]) for row in rows),
        "blank_outputs": sum(int(row["blank_output"]) for row in rows),
        "repetition_anomalies": sum(int(row["repetition_anomaly"]) for row in rows),
        "qwen_calls_total": sum(row["qwen_calls"] for row in rows),
        "qwen_calls_per_query": statistics.fmean(row["qwen_calls"] for row in rows),
        "cuda_reserved_interpretation": "allocator reserved memory; not physical dedicated VRAM",
    }


def analyze() -> dict:
    reference, candidate = _paired_rows()
    cfg = preregistered()
    overall = _pair_metrics(reference, candidate)
    write_json(
        OUTPUTS / "r4_1a_metrics.json",
        {
            "schema_version": 1,
            "created_utc": now_utc(),
            "scientific_status": cfg["scientific_status"],
            **overall,
        },
    )
    stats_cfg = cfg["statistics"]
    paired_statistics = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "comparison": "DIRECT_C5_minus_frozen_C3",
        "paired_bootstrap": {
            metric: bootstrap(reference, candidate, metric, stats_cfg["paired_bootstrap"]["seed"], stats_cfg["paired_bootstrap"]["draws"])
            for metric in ("acc", "f1")
        },
        "document_cluster_bootstrap": {
            metric: bootstrap(
                reference,
                candidate,
                metric,
                stats_cfg["document_cluster_bootstrap"]["seed"],
                stats_cfg["document_cluster_bootstrap"]["draws"],
                True,
            )
            for metric in ("acc", "f1")
        },
    }
    write_json(OUTPUTS / "r4_1a_paired_statistics.json", paired_statistics)
    transitions = {"schema_version": 1, "created_utc": now_utc(), **mcnemar(reference, candidate)}
    write_json(OUTPUTS / "r4_1a_transitions.json", transitions)
    subgroups = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "descriptive_only": True,
        "groups": {
            category: _pair_metrics(
                [row for row in reference if category in row["category_tags"]],
                [row for row in candidate if category in row["category_tags"]],
            )
            for category in CATEGORIES
        },
    }
    write_json(OUTPUTS / "r4_1a_subgroups.json", subgroups)
    conditioned = _conditioned(reference, candidate)
    page_addition = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "descriptive_only": True,
        "causal_claim": False,
        **conditioned,
    }
    write_json(OUTPUTS / "r4_1a_page_addition_analysis.json", page_addition)
    resource = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "DIRECT_C5": _resource(candidate),
        "frozen_C3": read_json(R1_RESOURCES)["C3"],
    }
    write_json(OUTPUTS / "r4_1a_resource_telemetry.json", resource)

    delta = overall["delta"]
    practical = delta["acc_percentage_points"] >= 0 and delta["f1_percentage_points"] >= 3.0 and transitions["rescues"] > transitions["regressions"]
    r = resource["DIRECT_C5"]
    engineering_checks = {
        "one_call_per_query": r["qwen_calls_per_query"] == 1,
        "oom_zero": r["oom"] == 0,
        "cpu_offload_zero": not r["cpu_offload"],
        "complete_150": r["n"] == 150 and r["failures"] == 0,
        "no_systematic_truncation_or_repetition": r["token_ceiling_hits"] == 0 and r["blank_outputs"] == 0 and r["repetition_anomalies"] == 0,
        "peak_cuda_under_10000_mib": r["peak_cuda_allocated_mb"] < 10000,
        "mean_latency_at_most_4000_ms": r["mean_latency_ms"] <= 4000,
        "p95_latency_at_most_6000_ms": r["p95_latency_ms"] <= 6000,
        "no_ocr": True,
        "no_new_model": True,
        "no_agent": True,
    }
    engineering = all(engineering_checks.values())
    paired_f1_positive = paired_statistics["paired_bootstrap"]["f1"]["ci95"][0] > 0
    cluster_f1_positive = paired_statistics["document_cluster_bootstrap"]["f1"]["ci95"][0] > 0
    if practical and engineering and paired_f1_positive and cluster_f1_positive:
        strength = "DIRECT_C5_STRONG_UPGRADE"
    elif practical and engineering:
        strength = "DIRECT_C5_PROMISING_UPGRADE"
    elif practical:
        strength = "DIRECT_C5_ENGINEERING_REJECTED"
    else:
        strength = "DIRECT_C5_NOT_SUPPORTED"
    if practical and engineering:
        decision = "SELECT_DIRECT_C5_UPGRADE"
        next_milestone = "R4.2_DIRECT_C5_FULL_OR_DEPLOYMENT_VALIDATION"
    elif practical:
        decision = "DIRECT_C5_ENGINEERING_FAIL"
        next_milestone = "R4.0B_PAGE_SELECTION_ONLY_GATE"
    elif delta["acc"] > 0 or delta["f1"] > 0:
        decision = "DIRECT_C5_WEAK_OR_MIXED"
        next_milestone = "R4.0B_PAGE_SELECTION_ONLY_GATE"
    else:
        decision = "DIRECT_C5_NOT_BETTER_THAN_C3"
        next_milestone = "R4.0B_PAGE_SELECTION_ONLY_GATE"
    decision_doc = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "practical_gate": {
            "pass": practical,
            "checks": {
                "delta_acc_pp_nonnegative": delta["acc_percentage_points"] >= 0,
                "delta_f1_pp_at_least_3": delta["f1_percentage_points"] >= 3.0,
                "rescues_greater_than_regressions": transitions["rescues"] > transitions["regressions"],
            },
        },
        "engineering_gate": {"pass": engineering, "checks": engineering_checks},
        "strength_classification": strength,
        "final_decision": decision,
        "next_recommended_milestone": next_milestone,
        "do_not_run_automatically": True,
    }
    write_json(OUTPUTS / "r4_1a_decision.json", decision_doc)
    return {
        "metrics": overall,
        "statistics": paired_statistics,
        "transitions": transitions,
        "subgroups": subgroups,
        "page_addition": page_addition,
        "resource": resource,
        "decision": decision_doc,
    }

