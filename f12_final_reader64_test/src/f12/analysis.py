from __future__ import annotations

import math
import random
import statistics
from collections import Counter, defaultdict

from .config import POPULATION, SYSTEMS, extracted_predictions, metrics_path
from .io_utils import read_json, read_jsonl, write_json
from .scoring import aggregate, score_answer

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")


def in_category(row: dict, category: str) -> bool:
    tags = set(row["category_tags"])
    if category == "single_page":
        return "single_page" in tags
    if category == "cross_page":
        return "cross_page" in tags
    if category == "text_layout":
        return "text_layout" in tags
    if category == "table":
        return "table" in tags
    if category == "chart_figure":
        return "chart_figure" in tags
    raise ValueError(category)


def score_system(system: str) -> list[dict]:
    population = read_json(POPULATION)
    extracted = read_jsonl(extracted_predictions(system))
    if len(extracted) != 150:
        raise RuntimeError(f"{system} extraction incomplete")
    scored = []
    for source, meta in zip(extracted, population):
        if source["sample_id"] != meta["sample_id"]:
            raise RuntimeError("Scoring population order mismatch")
        score = score_answer(meta["answer"], source["api_extracted_answer"], meta["answer_format"])
        scored.append(
            {
                **source,
                "gold_answer": meta["answer"],
                "answer_format": meta["answer_format"],
                "audited_gold_pages": meta["audited_evidence_pages"],
                "evidence_sources": meta["evidence_sources"],
                "category_tags": meta["category_tags"],
                "official_score": score,
                "official_acc_positive": score > 0,
            }
        )
    return scored


def system_metrics(system: str, rows: list[dict]) -> dict:
    result = {
        "system": system,
        "pages": 3 if system == "C3" else 5,
        "overall": aggregate(rows),
        "categories": {category: aggregate([row for row in rows if in_category(row, category)]) for category in CATEGORIES},
        "per_sample": [
            {
                "sample_id": row["sample_id"],
                "doc_id": row["doc_id"],
                "api_extracted_answer": row["api_extracted_answer"],
                "gold_answer": row["gold_answer"],
                "answer_format": row["answer_format"],
                "official_score": row["official_score"],
            }
            for row in rows
        ],
    }
    write_json(metrics_path(system), result)
    return result


def _metric(rows: list[dict], name: str) -> float:
    return aggregate(rows)[name]


def _sample_indices(rows: list[dict], category: str | None) -> list[int]:
    return [index for index, row in enumerate(rows) if category is None or in_category(row, category)]


def bootstrap(reference: list[dict], candidate: list[dict], metric: str, seed: int, draws: int = 10000, category: str | None = None, cluster: bool = False) -> dict:
    indices = _sample_indices(reference, category)
    rng = random.Random(seed)

    def delta(sampled: list[int]) -> float:
        return _metric([candidate[index] for index in sampled], metric) - _metric([reference[index] for index in sampled], metric)

    actual = delta(indices)
    values = []
    if cluster:
        grouped: dict[str, list[int]] = defaultdict(list)
        for index in indices:
            grouped[reference[index]["doc_id"]].append(index)
        documents = sorted(grouped)
        for _ in range(draws):
            sampled_docs = [documents[rng.randrange(len(documents))] for _ in documents]
            sampled = [index for doc_id in sampled_docs for index in grouped[doc_id]]
            values.append(delta(sampled))
        cluster_count = len(documents)
    else:
        for _ in range(draws):
            values.append(delta([indices[rng.randrange(len(indices))] for _ in indices]))
        cluster_count = None
    values.sort()
    return {"delta": actual, "ci95": [values[int(0.025 * draws)], values[int(0.975 * draws)]], "draws": draws, "seed": seed, "clusters": cluster_count}


def mcnemar(reference: list[dict], candidate: list[dict], category: str | None = None) -> dict:
    pairs = [(a, b) for a, b in zip(reference, candidate) if category is None or in_category(a, category)]
    rescue = sum(a["official_score"] == 0 and b["official_score"] > 0 for a, b in pairs)
    regression = sum(a["official_score"] > 0 and b["official_score"] == 0 for a, b in pairs)
    discordant = rescue + regression
    p_value = 1.0 if discordant == 0 else min(1.0, 2 * sum(math.comb(discordant, i) for i in range(min(rescue, regression) + 1)) / 2**discordant)
    return {"rescue": rescue, "regression": regression, "discordant": discordant, "exact_two_sided_p": p_value}


def transitions(reference: list[dict], candidate: list[dict], reference_name: str, candidate_name: str) -> dict:
    buckets: dict[str, list] = defaultdict(list)
    for a, b in zip(reference, candidate):
        x, y = a["official_score"], b["official_score"]
        kind = (
            "RESCUE" if x == 0 and y > 0 else
            "REGRESSION" if x > 0 and y == 0 else
            "PARTIAL_IMPROVEMENT" if x > 0 and y > x else
            "PARTIAL_REGRESSION" if y > 0 and y < x else
            "UNCHANGED"
        )
        record = {
            "sample_id": a["sample_id"],
            "doc_id": a["doc_id"],
            "question": a["question"],
            "gold_answer": a["gold_answer"],
            "audited_gold_pages": a["audited_gold_pages"],
            f"{reference_name}_pages": a["ordered_pages"],
            f"{candidate_name}_pages": b["ordered_pages"],
            f"{reference_name}_raw_prediction": a["raw_prediction"],
            f"{candidate_name}_raw_prediction": b["raw_prediction"],
            f"{reference_name}_extracted_answer": a["api_extracted_answer"],
            f"{candidate_name}_extracted_answer": b["api_extracted_answer"],
            f"{reference_name}_score": x,
            f"{candidate_name}_score": y,
        }
        buckets[kind].append(record)
    return {"comparison": f"{candidate_name}_vs_{reference_name}", "classes": {kind: {"count": len(buckets[kind]), "records": buckets[kind]} for kind in ("RESCUE", "REGRESSION", "PARTIAL_IMPROVEMENT", "PARTIAL_REGRESSION", "UNCHANGED")}}


def c3_context(c3: list[dict], c5: list[dict], s3: list[dict]) -> dict:
    def counts(a: list[dict], b: list[dict], a_name: str, b_name: str) -> dict:
        return {
            f"{a_name}_positive_{b_name}_zero": sum(x["official_score"] > 0 and y["official_score"] == 0 for x, y in zip(a, b)),
            f"{b_name}_positive_{a_name}_zero": sum(y["official_score"] > 0 and x["official_score"] == 0 for x, y in zip(a, b)),
            "both_positive": sum(x["official_score"] > 0 and y["official_score"] > 0 for x, y in zip(a, b)),
            "both_zero": sum(x["official_score"] == 0 and y["official_score"] == 0 for x, y in zip(a, b)),
        }
    return {"C3_vs_C5": counts(c3, c5, "C3", "C5"), "C3_vs_S3": counts(c3, s3, "C3", "S3"), "interpretation": "descriptive association only; no causal distraction claim"}


def comparison(candidate_name: str, reference_name: str, metrics: dict, resources: dict) -> dict:
    candidate, reference = metrics[candidate_name], metrics[reference_name]
    result = {
        "comparison": f"{candidate_name}_vs_{reference_name}",
        "overall": {name: {candidate_name: candidate["overall"][name], reference_name: reference["overall"][name], "delta": candidate["overall"][name] - reference["overall"][name]} for name in ("acc", "f1")},
        "categories": {
            category: {name: {candidate_name: candidate["categories"][category][name], reference_name: reference["categories"][category][name], "delta": candidate["categories"][category][name] - reference["categories"][category][name]} for name in ("acc", "f1")}
            for category in CATEGORIES
        },
        "reader_latency_delta_ms": resources[candidate_name]["logical_average_reader_ms"] - resources[reference_name]["logical_average_reader_ms"],
        "page_budget_delta": candidate["pages"] - reference["pages"],
    }
    return result


def analyze_resources(rows: dict[str, list[dict]], f11_resources: dict, generation_runs: list[dict]) -> tuple[dict, dict]:
    resources = {}
    for system in SYSTEMS:
        logical = rows[system]
        unique = [row for row in logical if not row["prediction_reused"]]
        latencies = [row["latency_ms"] for row in logical]
        tokens = [row["generation_tokens"] for row in logical]
        completed_runs = sum(event["system"] == system and event["event"] == "completed" for event in generation_runs)
        started_runs = sum(event["system"] == system and event["event"] == "started" for event in generation_runs)
        resources[system] = {
            "logical_predictions": len(logical),
            "unique_reader_calls": len(unique),
            "reused_calls": sum(row["prediction_reused"] for row in logical),
            "logical_average_reader_ms": statistics.fmean(latencies),
            "logical_median_reader_ms": statistics.median(latencies),
            "logical_p95_reader_ms": sorted(latencies)[math.ceil(0.95 * len(latencies)) - 1],
            "logical_max_reader_ms": max(latencies),
            "average_output_tokens": statistics.fmean(tokens),
            "peak_cuda_allocated_mb": max(row["cuda_telemetry"]["max_allocated_mb"] for row in logical),
            "peak_cuda_reserved_mb": max(row["cuda_telemetry"]["max_reserved_mb"] for row in logical),
            "oom_count": sum(row["oom"] for row in logical),
            "generation_failure_count": sum(row["status"] != "completed" for row in logical),
            "generation_process_starts": started_runs,
            "completed_generation_runs": completed_runs,
            "restart_count": max(0, started_runs - 1),
        }
    first = rows["C3"][0]["reader_environment"]
    resources["environment"] = {**first, "driver": "560.94", "wddm_note": "CUDA allocator allocated/reserved values are not physical dedicated VRAM usage under Windows WDDM."}
    colpali_ms = f11_resources["ColPali"]["query"]["average_query_ms"]
    bge_ms = f11_resources["BGE"]["query"]["average_query_ms"]
    retrieval = {"C3": colpali_ms, "C5": colpali_ms, "S3": colpali_ms + 0.9 * bge_ms}
    deployment = {
        system: {
            "pages": 3 if system == "C3" else 5,
            "retrieval_ms": retrieval[system],
            "reader_ms": resources[system]["logical_average_reader_ms"],
            "total_query_ms": retrieval[system] + resources[system]["logical_average_reader_ms"],
            "index_build_time_excluded": True,
        }
        for system in SYSTEMS
    }
    deployment["S3_logical_bge_invocation_rate"] = 0.9
    return resources, deployment


def run_analysis(generation_runs: list[dict], f11_resources: dict) -> dict:
    rows = {system: score_system(system) for system in SYSTEMS}
    metrics = {system: system_metrics(system, rows[system]) for system in SYSTEMS}
    resources, deployment = analyze_resources(rows, f11_resources, generation_runs)
    seed = 20260825
    cluster_seed = 20260826
    significance = {
        "S3_vs_C5": {
            "overall_acc": bootstrap(rows["C5"], rows["S3"], "acc", seed),
            "overall_f1": bootstrap(rows["C5"], rows["S3"], "f1", seed),
            "cross_page_acc": bootstrap(rows["C5"], rows["S3"], "acc", seed, category="cross_page"),
            "cross_page_f1": bootstrap(rows["C5"], rows["S3"], "f1", seed, category="cross_page"),
            "mcnemar_overall": mcnemar(rows["C5"], rows["S3"]),
            "mcnemar_cross_page": mcnemar(rows["C5"], rows["S3"], "cross_page"),
            "cluster_overall_acc": bootstrap(rows["C5"], rows["S3"], "acc", cluster_seed, cluster=True),
            "cluster_overall_f1": bootstrap(rows["C5"], rows["S3"], "f1", cluster_seed, cluster=True),
        },
        "C3_vs_C5": {
            "overall_acc": bootstrap(rows["C5"], rows["C3"], "acc", seed),
            "overall_f1": bootstrap(rows["C5"], rows["C3"], "f1", seed),
            "mcnemar_overall": mcnemar(rows["C5"], rows["C3"]),
            "cluster_overall_acc": bootstrap(rows["C5"], rows["C3"], "acc", cluster_seed, cluster=True),
        },
        "C3_vs_S3": {
            "overall_acc": bootstrap(rows["S3"], rows["C3"], "acc", seed),
            "overall_f1": bootstrap(rows["S3"], rows["C3"], "f1", seed),
            "mcnemar_overall": mcnemar(rows["S3"], rows["C3"]),
            "cluster_overall_acc": bootstrap(rows["S3"], rows["C3"], "acc", cluster_seed, cluster=True),
        },
    }
    return {"rows": rows, "metrics": metrics, "resources": resources, "deployment": deployment, "significance": significance}
