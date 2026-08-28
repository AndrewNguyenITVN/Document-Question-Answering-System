from __future__ import annotations

import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

from .config import ANSWER_EVAL_SOURCE, F11_OUTPUTS, F12_OUTPUTS, ORACLE_EXTRACTED, OUTPUTS, POPULATION, SYSTEMS, config, f11_pages, f12_extracted, f12_metrics, f12_raw
from .io_utils import read_json, read_jsonl, write_json, write_jsonl

B1_SOURCE = ANSWER_EVAL_SOURCE.parents[1]
if str(B1_SOURCE) not in sys.path:
    sys.path.insert(0, str(B1_SOURCE))
from b1_m3docrag.answer_eval import score_answer  # noqa: E402

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
CONDITION_ORDER = {"NONE": 0, "PARTIAL": 1, "COMPLETE": 2}


def aggregate(rows: list[dict]) -> dict:
    if not rows:
        return {"samples": 0, "acc": 0.0, "f1": 0.0, "precision": 0.0, "recall": 0.0}
    acc = sum(row["official_score"] for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted = [row for row in rows if row["api_extracted_answer"] != "Not answerable"]
    numerator = sum(row["official_score"] for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted) if predicted else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"samples": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def in_category(row: dict, category: str) -> bool:
    return category in set(row["category_tags"])


def retrieval_condition(retrieved: list[int], gold: list[int]) -> str:
    r, g = set(retrieved), set(gold)
    if not r & g:
        return "NONE"
    if g <= r:
        return "COMPLETE"
    return "PARTIAL"


def _f12_rows(population: list[dict]) -> dict[str, list[dict]]:
    result = {}
    for system in SYSTEMS:
        raw = {row["sample_id"]: row for row in read_jsonl(f12_raw(system))}
        extracted = {row["sample_id"]: row for row in read_jsonl(f12_extracted(system))}
        score_map = {row["sample_id"]: row["official_score"] for row in read_json(f12_metrics(system))["per_sample"]}
        rows = []
        for meta in population:
            sample_id = meta["sample_id"]
            rows.append({
                **meta, **raw[sample_id], "api_extracted_answer": extracted[sample_id]["api_extracted_answer"],
                "api_extracted_format": extracted[sample_id].get("api_extracted_format"),
                "api_extraction_raw": extracted[sample_id].get("api_extraction_raw"),
                "api_extraction_request_id": extracted[sample_id].get("api_extraction_request_id"),
                "gold_answer": meta["answer"], "official_score": score_map[sample_id],
                "official_acc_positive": score_map[sample_id] > 0,
            })
        result[system] = rows
    return result


def _oracle_rows(population: list[dict]) -> list[dict]:
    extracted = read_jsonl(ORACLE_EXTRACTED)
    if len(extracted) != 150:
        raise RuntimeError("Oracle extraction incomplete")
    rows = []
    for source, meta in zip(extracted, population):
        if source["sample_id"] != meta["sample_id"]:
            raise RuntimeError("Oracle/population order mismatch")
        score = 0.0 if source["status"] == "runtime_failure" else score_answer(meta["answer"], source["api_extracted_answer"], meta["answer_format"])
        rows.append({
            **source, "gold_answer": meta["answer"], "answer_format": meta["answer_format"],
            "audited_gold_pages": meta["audited_evidence_pages"], "evidence_sources": meta["evidence_sources"],
            "category_tags": meta["category_tags"], "official_score": score, "official_acc_positive": score > 0,
        })
    return rows


def bootstrap(reference: list[dict], candidate: list[dict], metric: str, seed: int, draws: int, cluster: bool = False) -> dict:
    indices = list(range(len(reference)))
    rng = random.Random(seed)
    def delta(sampled: list[int]) -> float:
        return aggregate([candidate[i] for i in sampled])[metric] - aggregate([reference[i] for i in sampled])[metric]
    actual = delta(indices)
    values = []
    clusters = None
    if cluster:
        grouped = defaultdict(list)
        for index, row in enumerate(reference):
            grouped[row["doc_id"]].append(index)
        docs = sorted(grouped)
        clusters = len(docs)
        for _ in range(draws):
            sampled_docs = [docs[rng.randrange(len(docs))] for _ in docs]
            values.append(delta([index for doc in sampled_docs for index in grouped[doc]]))
    else:
        for _ in range(draws):
            values.append(delta([indices[rng.randrange(len(indices))] for _ in indices]))
    values.sort()
    return {"delta": actual, "ci95": [values[int(0.025 * draws)], values[int(0.975 * draws)]], "draws": draws, "seed": seed, "clusters": clusters}


def _condition_artifact(population: list[dict], f12_rows: dict[str, list[dict]]) -> tuple[list[dict], dict[str, dict[str, str]]]:
    condition_map = {system: {} for system in SYSTEMS}
    records = []
    for index, meta in enumerate(population):
        systems = {}
        gold = meta["audited_evidence_pages"]
        for system in SYSTEMS:
            retrieved = f12_rows[system][index]["ordered_pages"]
            condition = retrieval_condition(retrieved, gold)
            condition_map[system][meta["sample_id"]] = condition
            systems[system] = {
                "retrieved_pages": retrieved, "condition": condition,
                "gold_intersection": [page for page in gold if page in set(retrieved)],
                "gold_complete": set(gold) <= set(retrieved),
            }
        records.append({"sample_id": meta["sample_id"], "doc_id": meta["doc_id"], "audited_gold_pages": gold, "systems": systems})
    write_jsonl(OUTPUTS / "f13_retrieval_conditions.jsonl", records)
    return records, condition_map


def _conditioned_qa(f12_rows: dict[str, list[dict]], condition_map: dict[str, dict[str, str]]) -> dict:
    output = {}
    for system in SYSTEMS:
        output[system] = {}
        for condition in ("NONE", "PARTIAL", "COMPLETE"):
            subset = [row for row in f12_rows[system] if condition_map[system][row["sample_id"]] == condition]
            output[system][condition] = aggregate(subset)
    write_json(OUTPUTS / "f13_retrieval_conditioned_qa.json", output)
    return output


def _error_decomposition(f12_rows: dict[str, list[dict]], oracle: list[dict], condition_map: dict[str, dict[str, str]], sensitivity: dict) -> dict:
    systems = {}
    for system in SYSTEMS:
        buckets = defaultdict(list)
        for row in f12_rows[system]:
            condition = condition_map[system][row["sample_id"]]
            if row["official_score"] > 0 and condition != "COMPLETE":
                kind = "INCOMPLETE_RETRIEVAL_BUT_QA_CORRECT"
            elif row["official_score"] == 0 and condition == "NONE":
                kind = "RETRIEVAL_MISS"
            elif row["official_score"] == 0 and condition == "PARTIAL":
                kind = "PARTIAL_EVIDENCE_FAILURE"
            elif row["official_score"] == 0 and condition == "COMPLETE":
                kind = "COMPLETE_EVIDENCE_READER_FAILURE_CANDIDATE"
            else:
                kind = "QA_CORRECT_WITH_COMPLETE_EVIDENCE"
            buckets[kind].append(row["sample_id"])
        systems[system] = {kind: {"count": len(ids), "sample_ids": ids} for kind, ids in sorted(buckets.items())}
    oracle_failures = [row["sample_id"] for row in oracle if row["official_score"] == 0]
    runtime = [row["sample_id"] for row in oracle if row["status"] == "runtime_failure"]
    result = {
        "correctness_rule": "official_score > 0", "systems": systems,
        "ORACLE_READER_FAILURE": {"count": len(oracle_failures), "sample_ids": oracle_failures},
        "EVALUATOR_EXTRACTION_ANOMALY_FLAG": {"count": sensitivity["flag_count"], "sample_ids": sorted({row["sample_id"] for row in sensitivity["flags"]})},
        "RUNTIME_FAILURE": {"count": len(runtime), "sample_ids": runtime},
        "causal_claim": False,
    }
    write_json(OUTPUTS / "f13_error_decomposition.json", result)
    return result


def _context_analyses(population: list[dict], f12_rows: dict[str, list[dict]], oracle: list[dict], condition_map: dict[str, dict[str, str]]) -> tuple[dict, dict]:
    oracle_by_id = {row["sample_id"]: row for row in oracle}
    pop_by_id = {row["sample_id"]: row for row in population}
    by_system = {system: {row["sample_id"]: row for row in rows} for system, rows in f12_rows.items()}
    if any(by_system["C3"][sample_id]["ordered_pages"] != by_system["C5"][sample_id]["ordered_pages"][:3] for sample_id in pop_by_id):
        raise RuntimeError("C3 is not a strict ordered prefix of C5")

    def detail(sample_id: str, left: str, right: str) -> dict:
        a, b, meta = by_system[left][sample_id], by_system[right][sample_id], pop_by_id[sample_id]
        extra = b["ordered_pages"][3:] if left == "C3" and right == "C5" else []
        return {
            "sample_id": sample_id, "doc_id": meta["doc_id"], "gold_pages": meta["audited_evidence_pages"],
            f"{left}_pages": a["ordered_pages"], f"{right}_pages": b["ordered_pages"],
            "additional_pages": extra, "additional_pages_contain_gold": any(page in set(meta["audited_evidence_pages"]) for page in extra),
            f"{left}_condition": condition_map[left][sample_id], f"{right}_condition": condition_map[right][sample_id],
            f"{left}_raw_answer": a["raw_prediction"], f"{right}_raw_answer": b["raw_prediction"],
            f"{left}_extracted_answer": a["api_extracted_answer"], f"{right}_extracted_answer": b["api_extracted_answer"],
            f"{left}_score": a["official_score"], f"{right}_score": b["official_score"],
            f"{left}_output_tokens": a["generation_tokens"], f"{right}_output_tokens": b["generation_tokens"],
            f"{left}_latency_ms": a["latency_ms"], f"{right}_latency_ms": b["latency_ms"],
            "oracle_raw_answer": oracle_by_id[sample_id]["raw_prediction"], "oracle_extracted_answer": oracle_by_id[sample_id]["api_extracted_answer"], "oracle_score": oracle_by_id[sample_id]["official_score"],
        }

    def paired_counts(left: str, right: str) -> dict:
        pairs = [(by_system[left][row["sample_id"]], by_system[right][row["sample_id"]]) for row in population]
        return {
            f"{left}_correct_{right}_wrong": sum(a["official_score"] > 0 and b["official_score"] == 0 for a, b in pairs),
            f"{right}_correct_{left}_wrong": sum(b["official_score"] > 0 and a["official_score"] == 0 for a, b in pairs),
            "both_correct": sum(a["official_score"] > 0 and b["official_score"] > 0 for a, b in pairs),
            "both_wrong": sum(a["official_score"] == 0 and b["official_score"] == 0 for a, b in pairs),
        }

    burden_ids = [row["sample_id"] for row in population if by_system["C3"][row["sample_id"]]["official_score"] > 0 and by_system["C5"][row["sample_id"]]["official_score"] == 0]
    benefit_ids = [row["sample_id"] for row in population if by_system["C5"][row["sample_id"]]["official_score"] > 0 and by_system["C3"][row["sample_id"]]["official_score"] == 0]
    c3_c5 = {
        "prefix_verified": True, "counts": paired_counts("C3", "C5"),
        "CONTEXT_BURDEN_CANDIDATES": {"count": len(burden_ids), "records": [detail(sample_id, "C3", "C5") for sample_id in burden_ids]},
        "EXPANSION_BENEFIT_CANDIDATES": {"count": len(benefit_ids), "records": [detail(sample_id, "C3", "C5") for sample_id in benefit_ids]},
        "interpretation": "descriptive association only; not proof that extra pages cause distraction",
    }
    write_json(OUTPUTS / "f13_c3_c5_context_burden.json", c3_c5)
    c3_s3 = {
        "superset_assumed": False, "counts": paired_counts("C3", "S3"),
        "C3_correct_S3_wrong": [detail(row["sample_id"], "C3", "S3") for row in population if by_system["C3"][row["sample_id"]]["official_score"] > 0 and by_system["S3"][row["sample_id"]]["official_score"] == 0],
        "S3_correct_C3_wrong": [detail(row["sample_id"], "S3", "C3") for row in population if by_system["S3"][row["sample_id"]]["official_score"] > 0 and by_system["C3"][row["sample_id"]]["official_score"] == 0],
        "interpretation": "descriptive page-composition analysis only",
    }
    write_json(OUTPUTS / "f13_c3_s3_context_analysis.json", c3_s3)
    return c3_c5, c3_s3


def _transition_analysis(population: list[dict], f12_rows: dict[str, list[dict]], oracle: list[dict], condition_map: dict[str, dict[str, str]]) -> dict:
    frozen = read_json(F12_OUTPUTS / "f12_s3_vs_c5_qa_transitions.json")
    expected_counts = {name: value["count"] for name, value in frozen["classes"].items()}
    by_system = {system: {row["sample_id"]: row for row in rows} for system, rows in f12_rows.items()}
    oracle_by_id = {row["sample_id"]: row for row in oracle}
    meta = {row["sample_id"]: row for row in population}
    text_available = {row["sample_id"]: row.get("text_available") for row in read_jsonl(f11_pages("S3"))}
    records = []
    observed = Counter()
    for sample in population:
        sample_id = sample["sample_id"]
        c5, s3 = by_system["C5"][sample_id], by_system["S3"][sample_id]
        x, y = c5["official_score"], s3["official_score"]
        kind = "RESCUE" if x == 0 and y > 0 else "REGRESSION" if x > 0 and y == 0 else "PARTIAL_IMPROVEMENT" if x > 0 and y > x else "PARTIAL_REGRESSION" if y > 0 and y < x else "UNCHANGED"
        observed[kind] += 1
        if kind == "UNCHANGED":
            continue
        c5_condition, s3_condition = condition_map["C5"][sample_id], condition_map["S3"][sample_id]
        if CONDITION_ORDER[s3_condition] > CONDITION_ORDER[c5_condition]:
            association = "retrieval_condition_improvement"
        elif CONDITION_ORDER[s3_condition] < CONDITION_ORDER[c5_condition]:
            association = "retrieval_condition_regression"
        elif set(c5["ordered_pages"]) & set(sample["audited_evidence_pages"]) == set(s3["ordered_pages"]) & set(sample["audited_evidence_pages"]):
            association = "same_exact_evidence_sufficiency_different_or_same_context"
        else:
            association = "same_retrieval_condition_different_context_composition"
        records.append({
            "class": kind, "sample_id": sample_id, "doc_id": sample["doc_id"], "text_available": text_available[sample_id],
            "gold_pages": sample["audited_evidence_pages"], "C5_pages": c5["ordered_pages"], "S3_pages": s3["ordered_pages"],
            "C5_condition": c5_condition, "S3_condition": s3_condition, "association": association,
            "C5_raw": c5["raw_prediction"], "S3_raw": s3["raw_prediction"],
            "C5_extracted": c5["api_extracted_answer"], "S3_extracted": s3["api_extracted_answer"],
            "C5_score": x, "S3_score": y, "oracle_raw": oracle_by_id[sample_id]["raw_prediction"],
            "oracle_extracted": oracle_by_id[sample_id]["api_extracted_answer"], "oracle_score": oracle_by_id[sample_id]["official_score"],
        })
    if dict(observed) != expected_counts:
        raise RuntimeError(f"Frozen S3/C5 transition mismatch: {dict(observed)} != {expected_counts}")
    result = {"frozen_counts_verified": expected_counts, "diagnostic_records": records, "causal_claim": False}
    write_json(OUTPUTS / "f13_s3_c5_transition_analysis.json", result)
    return result


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def evaluator_sensitivity(f12_rows: dict[str, list[dict]], oracle: list[dict]) -> dict:
    flags = []
    for system, rows in {**f12_rows, "ORACLE": oracle}.items():
        for row in rows:
            gold, raw, extracted = _norm(row["gold_answer"]), _norm(row["raw_prediction"]), _norm(row["api_extracted_answer"])
            if row["official_score"] == 0 and len(gold) >= 3 and gold in raw and gold not in extracted:
                flags.append({"sample_id": row["sample_id"], "system": system, "flag": "RAW_CONTAINS_NORMALIZED_GOLD_BUT_EXTRACTED_DOES_NOT", "raw": row["raw_prediction"], "extracted": row["api_extracted_answer"], "gold": row["gold_answer"], "official_score": row["official_score"]})
            if not str(row.get("api_extracted_answer", "")).strip():
                flags.append({"sample_id": row["sample_id"], "system": system, "flag": "EMPTY_EXTRACTED_OUTPUT", "official_score": row["official_score"]})
    result = {"policy": "conservative deterministic flags; diagnostic only", "official_scores_modified": False, "flag_count": len(flags), "flags": flags}
    write_json(OUTPUTS / "f13_evaluator_sensitivity.json", result)
    return result


def run_analysis() -> dict:
    population = read_json(POPULATION)
    f12_rows = _f12_rows(population)
    oracle = _oracle_rows(population)
    oracle_metrics = {
        "system": "Oracle64", "pages": "variable", "retrieval_condition": "audited gold", "overall": aggregate(oracle),
        "categories": {category: aggregate([row for row in oracle if in_category(row, category)]) for category in CATEGORIES},
        "per_sample": [{"sample_id": row["sample_id"], "doc_id": row["doc_id"], "gold_answer": row["gold_answer"], "api_extracted_answer": row["api_extracted_answer"], "official_score": row["official_score"]} for row in oracle],
    }
    write_json(OUTPUTS / "f13_oracle_metrics.json", oracle_metrics)
    _, condition_map = _condition_artifact(population, f12_rows)
    conditioned = _conditioned_qa(f12_rows, condition_map)
    sensitivity = evaluator_sensitivity(f12_rows, oracle)
    errors = _error_decomposition(f12_rows, oracle, condition_map, sensitivity)
    c3_c5, c3_s3 = _context_analyses(population, f12_rows, oracle, condition_map)
    transitions = _transition_analysis(population, f12_rows, oracle, condition_map)
    wrong_summary = {}
    for system in SYSTEMS:
        wrong = [row for row in f12_rows[system] if row["official_score"] == 0]
        counts = Counter(condition_map[system][row["sample_id"]] for row in wrong)
        wrong_summary[system] = {"wrong_answers": len(wrong), **{condition: {"count": counts[condition], "fraction_of_wrong": counts[condition] / len(wrong) if wrong else 0.0} for condition in ("NONE", "PARTIAL", "COMPLETE")}}
    bottleneck = {
        "system_wrong_answer_conditions": wrong_summary,
        "oracle_failure_rate": sum(row["official_score"] == 0 for row in oracle) / len(oracle),
        "oracle_failure_count": sum(row["official_score"] == 0 for row in oracle),
        "continuous_gaps": {system: {metric: oracle_metrics["overall"][metric] - read_json(f12_metrics(system))["overall"][metric] for metric in ("acc", "f1")} for system in SYSTEMS},
        "threshold_used": False,
    }
    write_json(OUTPUTS / "f13_bottleneck_summary.json", bottleneck)
    stats_cfg = config()["statistics"]
    significance = {}
    for system in SYSTEMS:
        significance[f"Oracle_vs_{system}"] = {
            "paired_acc": bootstrap(f12_rows[system], oracle, "acc", stats_cfg["paired_seed"], stats_cfg["draws"]),
            "paired_f1": bootstrap(f12_rows[system], oracle, "f1", stats_cfg["paired_seed"], stats_cfg["draws"]),
            "cluster_acc": bootstrap(f12_rows[system], oracle, "acc", stats_cfg["cluster_seed"], stats_cfg["draws"], cluster=True),
            "cluster_f1": bootstrap(f12_rows[system], oracle, "f1", stats_cfg["cluster_seed"], stats_cfg["draws"], cluster=True),
        }
    write_json(OUTPUTS / "f13_oracle_significance.json", significance)
    unique = [row for row in oracle if not row["prediction_reused"] and row["status"] != "runtime_failure"]
    latencies = [row["latency_ms"] for row in unique]
    runs = read_jsonl(OUTPUTS / "f13_generation_runs.jsonl")
    page_latency = {}
    for page_count in sorted({row["gold_page_count"] for row in unique}):
        values = [row["latency_ms"] for row in unique if row["gold_page_count"] == page_count]
        page_latency[str(page_count)] = {"n": len(values), "average_ms": statistics.fmean(values), "median_ms": statistics.median(values)}
    resource = {
        "logical_predictions": 150, "unique_reader_calls": len(unique), "reused_calls": sum(row["prediction_reused"] for row in oracle),
        "average_latency_ms": statistics.fmean(latencies) if latencies else 0.0, "median_latency_ms": statistics.median(latencies) if latencies else 0.0,
        "p95_latency_ms": sorted(latencies)[math.ceil(0.95 * len(latencies)) - 1] if latencies else 0.0, "max_latency_ms": max(latencies) if latencies else 0.0,
        "peak_cuda_allocated_mb": max((row["cuda_telemetry"]["max_allocated_mb"] for row in unique), default=0.0),
        "peak_cuda_reserved_mb": max((row["cuda_telemetry"]["max_reserved_mb"] for row in unique), default=0.0),
        "oom_count": sum(row["oom"] for row in oracle), "failure_count": sum(row["status"] == "runtime_failure" for row in oracle),
        "generation_process_starts": sum(row["event"] == "started" for row in runs), "restart_count": max(0, sum(row["event"] == "started" for row in runs) - 1),
        "gold_page_count_vs_latency": page_latency,
        "environment": next((row.get("reader_environment") for row in oracle if row.get("reader_environment")), None),
        "wddm_note": "CUDA allocator allocated/reserved values are not physical dedicated VRAM usage under Windows WDDM.",
        "diagnostic_only": True,
    }
    write_json(OUTPUTS / "f13_resource_telemetry.json", resource)
    return {"oracle": oracle, "oracle_metrics": oracle_metrics, "conditioned": conditioned, "errors": errors, "bottleneck": bottleneck, "c3_c5": c3_c5, "c3_s3": c3_s3, "transitions": transitions, "sensitivity": sensitivity, "significance": significance, "resource": resource}
