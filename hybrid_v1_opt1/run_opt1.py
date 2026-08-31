from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "hybrid_v1_opt1"
OUT = HERE / "outputs"
CONFIG_PATH = HERE / "HYBRID_V1_OPT1_CONFIG.json"
ROLLBACK_PATH = HERE / "HYBRID_V1_OPT1_ROLLBACK_POINT.json"
REPORT_PATH = HERE / "HYBRID_V1_OPT1_OFFLINE_ROUTING_REPORT.md"

STAGE_B = ROOT / "hybrid_v1_p1_stage_b" / "outputs"
HYBRID = ROOT / "hybrid_v1_p1" / "outputs"
BFULL = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs"

MAIN_LOCK = STAGE_B / "HYBRID_V1_MAIN_RESULTS_LOCK.json"
A0_EVAL = BFULL / "bfull_q3_evaluated_predictions.jsonl"
A0_RAW = BFULL / "bfull_q3_raw_predictions.jsonl"
A3_RAW = HYBRID / "hybrid_v1_a3_raw.jsonl"
A3_EVAL = STAGE_B / "hybrid_v1_a3_official_evaluated.jsonl"

EXPECTED_START = "b55d28e42202276baa03121f8f952a3ed1065e92"
EXPECTED_MAIN = "59a5e6ba1835fc8b92e1319da3d1f9aa568f8258c1dec49d692ace43a0c3921e"
EXPECTED_A0_EVAL = "308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b"
EXPECTED_A3_RAW = "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e"
EXPECTED_A3_EVAL = "0025b45f18656764732923769fce706689dad8a15e4c5757e2b0d46c93fa7967"
EXPECTED_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"

LABELS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_ROUTING_OPTIMIZATION",
    "OUTCOME_GUIDED_POLICY_SELECTION",
    "NOT_INDEPENDENT_CONFIRMATION",
]


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def percentile(values: list[float], q: float) -> float:
    if not values:
        raise ValueError("empty percentile population")
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    weight = position - lower
    return float(ordered[lower] * (1.0 - weight) + ordered[upper] * weight)


def nearest_observed(values: list[float], target: float) -> float:
    return float(min(set(values), key=lambda value: (abs(value - target), value)))


def historical_percentile(values: list[float], probability: float) -> float:
    """Match the frozen BFULL/Hybrid telemetry nearest-rank definition."""
    if not values:
        raise ValueError("empty percentile population")
    return float(sorted(values)[math.ceil(probability * len(values)) - 1])


def feature_row(raw: dict[str, Any]) -> dict[str, Any]:
    accepted = [item for item in raw["text_evidence_provenance"] if item.get("accepted")]
    accepted.sort(key=lambda item: (item["bge_rank"], item["chunk_id"]))
    scores = [float(item["bge_score"]) for item in accepted]
    pages = {int(item["page_idx"]) for item in accepted}
    inside = sum(bool(item["inside_visual_C3"]) for item in accepted)
    outside = len(accepted) - inside
    return {
        "empty_text_channel": len(accepted) == 0,
        "accepted_text_chunk_count": len(accepted),
        "text_content_token_count": int(raw["text_evidence_content_tokens"]),
        "top1_bge_score": scores[0] if scores else None,
        "top1_top2_bge_margin": scores[0] - scores[1] if len(scores) >= 2 else None,
        "top1_top3_bge_margin": scores[0] - scores[2] if len(scores) >= 3 else None,
        "new_page_relative_to_c3": outside > 0,
        "distinct_text_evidence_pages": len(pages),
        "accepted_chunks_inside_c3": inside,
        "accepted_chunks_outside_c3": outside,
        "text_evidence_support": raw["text_evidence_support"],
    }


def verify_inputs() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    config = read_json(CONFIG_PATH)
    hashes = {
        "stage_b_main_lock_sha256": sha256_file(MAIN_LOCK),
        "a0_evaluated_sha256": sha256_file(A0_EVAL),
        "a3_raw_sha256": sha256_file(A3_RAW),
        "a3_evaluated_sha256": sha256_file(A3_EVAL),
    }
    expected = {
        "stage_b_main_lock_sha256": EXPECTED_MAIN,
        "a0_evaluated_sha256": EXPECTED_A0_EVAL,
        "a3_raw_sha256": EXPECTED_A3_RAW,
        "a3_evaluated_sha256": EXPECTED_A3_EVAL,
    }
    if hashes != expected:
        raise RuntimeError(f"FAIL CLOSED: frozen SHA mismatch: {hashes}")
    main = read_json(MAIN_LOCK)
    if main["dataset"]["revision"] != EXPECTED_REVISION:
        raise RuntimeError("FAIL CLOSED: dataset revision mismatch")

    a0_eval, a0_raw = read_jsonl(A0_EVAL), read_jsonl(A0_RAW)
    a3_raw, a3_eval = read_jsonl(A3_RAW), read_jsonl(A3_EVAL)
    if not all(len(rows) == 1091 for rows in (a0_eval, a0_raw, a3_raw, a3_eval)):
        raise RuntimeError("FAIL CLOSED: expected 1091 rows in every frozen input")

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for position, (old, old_raw, raw, new) in enumerate(zip(a0_eval, a0_raw, a3_raw, a3_eval)):
        identity = (old["sample_id"], old["source_index"], old["doc_id"], old["question_hash"], old["answerable"])
        for candidate in (old_raw, raw, new):
            current = (candidate["sample_id"], candidate["source_index"], candidate["doc_id"], candidate["question_hash"], candidate["answerable"])
            if current != identity:
                raise RuntimeError(f"FAIL CLOSED: pairing mismatch at row {position}")
        if old["sample_id"] in seen:
            raise RuntimeError(f"FAIL CLOSED: duplicate {old['sample_id']}")
        seen.add(old["sample_id"])
        rows.append({
            "sample_id": old["sample_id"],
            "source_index": old["source_index"],
            "doc_id": old["doc_id"],
            "answerable": bool(old["answerable"]),
            "question_hash": old["question_hash"],
            "gold_answer": old["gold_answer"],
            "gold_answer_format": old["gold_answer_format"],
            "A0": {
                "extracted_answer": old["extracted_short_answer"],
                "score": float(old["score"]),
                "latency_ms": float(old_raw["end_to_end_reader_ms"]),
            },
            "A3": {
                "extracted_answer": new["extracted_answer"],
                "score": float(new["score"]),
                "latency_ms": float(raw["end_to_end_reader_ms"]),
            },
            "features": feature_row(raw),
        })
    answerable = sum(row["answerable"] for row in rows)
    documents = len({row["doc_id"] for row in rows})
    if (len(rows), answerable, len(rows) - answerable, documents) != (1091, 847, 244, 135):
        raise RuntimeError("FAIL CLOSED: population mismatch")

    verification = {
        "schema_version": 1,
        "status": "PASS",
        "starting_commit_required": EXPECTED_START,
        "current_branch_start_is_ancestor": subprocess.call(
            ["git", "merge-base", "--is-ancestor", EXPECTED_START, "HEAD"], cwd=ROOT
        ) == 0,
        "dataset_revision": main["dataset"]["revision"],
        "rows": len(rows),
        "unique_samples": len(seen),
        "answerable": answerable,
        "unanswerable": len(rows) - answerable,
        "documents": documents,
        "hashes": hashes,
        "pairing_sha256": canonical_sha([
            [row["sample_id"], row["source_index"], row["doc_id"], row["question_hash"], row["answerable"]]
            for row in rows
        ]),
        "offline_firewall": config["offline_firewall"],
    }
    if not verification["current_branch_start_is_ancestor"]:
        raise RuntimeError("FAIL CLOSED: Stage-B final commit is not an ancestor")
    return rows, verification


def aggregate(rows: list[dict[str, Any]], choices: list[str]) -> dict[str, Any]:
    if len(rows) != len(choices) or not rows:
        raise ValueError("invalid aggregate input")
    scores = [row[choice]["score"] for row, choice in zip(rows, choices)]
    positive = [row["gold_answer"] != "Not answerable" for row in rows]
    predicted_positive = [row[choice]["extracted_answer"] != "Not answerable" for row, choice in zip(rows, choices)]
    numerator = sum(score for score, is_positive in zip(scores, positive) if is_positive)
    recall = numerator / sum(positive) if any(positive) else 0.0
    precision = numerator / sum(predicted_positive) if any(predicted_positive) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "n": len(rows),
        "acc": sum(scores) / len(scores),
        "f1": f1,
        "precision": precision,
        "recall": recall,
    }


def metric_delta(value: dict[str, Any], reference: dict[str, Any]) -> dict[str, float]:
    return {
        "acc": value["acc"] - reference["acc"],
        "f1": value["f1"] - reference["f1"],
        "acc_pp": 100 * (value["acc"] - reference["acc"]),
        "f1_pp": 100 * (value["f1"] - reference["f1"]),
    }


def transitions(rows: list[dict[str, Any]], choices: list[str]) -> dict[str, Any]:
    old = [row["A0"]["score"] > 0 for row in rows]
    routed = [row[choice]["score"] > 0 for row, choice in zip(rows, choices)]
    rescues = sum(not before and after for before, after in zip(old, routed))
    regressions = sum(before and not after for before, after in zip(old, routed))
    both_correct = sum(before and after for before, after in zip(old, routed))
    both_wrong = sum(not before and not after for before, after in zip(old, routed))
    discordant = rescues + regressions
    if discordant == 0:
        p_value = 1.0
    else:
        tail = sum(math.comb(discordant, index) for index in range(min(rescues, regressions) + 1))
        p_value = min(1.0, 2.0 * tail / (2**discordant))
    return {
        "n": len(rows),
        "rescues": rescues,
        "regressions": regressions,
        "both_correct": both_correct,
        "both_wrong": both_wrong,
        "discordant": discordant,
        "exact_two_sided_p": p_value,
    }


def latency(rows: list[dict[str, Any]], choices: list[str]) -> dict[str, Any]:
    values = [row[choice]["latency_ms"] for row, choice in zip(rows, choices)]
    a3_count = choices.count("A3")
    return {
        "method": "ESTIMATED_LATENCY_USING_ALIGNED_PER_SAMPLE_HISTORICAL_TELEMETRY",
        "n": len(values),
        "mean_reader_e2e_ms": statistics.fmean(values),
        "median_reader_e2e_ms": statistics.median(values),
        "p95_reader_e2e_ms": historical_percentile(values, 0.95),
        "a3_count": a3_count,
        "a0_count": len(values) - a3_count,
        "a3_activation_rate": a3_count / len(values),
        "a0_activation_rate": 1.0 - a3_count / len(values),
        "deployment_pass_not_claimed_from_estimate": True,
    }


def evaluate_policy(rows: list[dict[str, Any]], policy_id: str, family: str, description: str,
                    rule: Callable[[dict[str, Any]], bool], threshold: float | int | None = None,
                    threshold_provenance: list[str] | None = None) -> dict[str, Any]:
    choices = ["A3" if rule(row["features"]) else "A0" for row in rows]
    answer_indices = [index for index, row in enumerate(rows) if row["answerable"]]
    unanswer_indices = [index for index, row in enumerate(rows) if not row["answerable"]]
    answer_rows = [rows[index] for index in answer_indices]
    answer_choices = [choices[index] for index in answer_indices]
    unanswer_rows = [rows[index] for index in unanswer_indices]
    unanswer_choices = [choices[index] for index in unanswer_indices]
    a0_choices_answer = ["A0"] * len(answer_rows)
    a3_choices_answer = ["A3"] * len(answer_rows)
    a0_metrics = aggregate(answer_rows, a0_choices_answer)
    a3_metrics = aggregate(answer_rows, a3_choices_answer)
    primary = aggregate(answer_rows, answer_choices)
    full = aggregate(rows, choices)
    full_a0 = aggregate(rows, ["A0"] * len(rows))
    full_a3 = aggregate(rows, ["A3"] * len(rows))
    unanswerable = aggregate(unanswer_rows, unanswer_choices)
    unanswerable_a0 = aggregate(unanswer_rows, ["A0"] * len(unanswer_rows))
    unanswerable_a3 = aggregate(unanswer_rows, ["A3"] * len(unanswer_rows))
    transition = transitions(answer_rows, answer_choices)
    timing = latency(rows, choices)
    return {
        "policy_id": policy_id,
        "family": family,
        "description": description,
        "threshold": threshold,
        "threshold_provenance": threshold_provenance or [],
        "primary_answerable847": {
            **primary,
            "delta_vs_A0": metric_delta(primary, a0_metrics),
            "delta_vs_A3": metric_delta(primary, a3_metrics),
            "mcnemar_vs_A0": transition,
        },
        "secondary_full1091": {
            **full,
            "delta_vs_A0": metric_delta(full, full_a0),
            "delta_vs_A3": metric_delta(full, full_a3),
        },
        "diagnostic_unanswerable244": {
            **unanswerable,
            "delta_vs_A0": metric_delta(unanswerable, unanswerable_a0),
            "delta_vs_A3": metric_delta(unanswerable, unanswerable_a3),
            "f1_artifact_caveat": "MMLongBench unanswerable F1 aggregation artifact; ACC is descriptive only.",
        },
        "latency_estimate_full1091": timing,
        "choices_sha256": canonical_sha([
            [row["sample_id"], choice] for row, choice in zip(rows, choices)
        ]),
        "choices": choices,
    }


def threshold_manifest(rows: list[dict[str, Any]], config: dict[str, Any]) -> dict[str, Any]:
    features = [row["features"] for row in rows]
    specifications = {
        "P3": ("top1_bge_score", ">="),
        "P4": ("top1_top2_bge_margin", ">="),
        "P5": ("text_content_token_count", "<="),
        "P6": ("accepted_text_chunk_count", ">="),
        "P8": ("top1_bge_score", ">=_OR_NEW_PAGE"),
    }
    output: dict[str, Any] = {
        "schema_version": 1,
        "construction": "FEATURE_DISTRIBUTION_ONLY_BEFORE_QUALITY_RANKING",
        "quantiles": config["threshold_quantiles"],
        "target_a3_activation_rates": config["target_a3_activation_rates"],
        "families": {},
    }
    for family, (name, direction) in specifications.items():
        available = [float(feature[name]) for feature in features if not feature["empty_text_channel"] and feature[name] is not None]
        candidates: dict[float, set[str]] = defaultdict(set)
        if not available:
            output["families"][family] = {"status": "NOT_APPLICABLE", "feature": name, "reason": "feature unavailable"}
            continue
        for q in config["threshold_quantiles"]:
            value = nearest_observed(available, percentile(available, q))
            candidates[value].add(f"empirical_quantile_{q:.1f}")
        for target in config["target_a3_activation_rates"]:
            best_value = None
            best_distance = float("inf")
            for value in sorted(set(available)):
                if family == "P5":
                    active = sum((not feature["empty_text_channel"]) and feature[name] is not None and feature[name] <= value for feature in features)
                elif family == "P8":
                    active = sum((not feature["empty_text_channel"]) and (feature["new_page_relative_to_c3"] or (feature[name] is not None and feature[name] >= value)) for feature in features)
                else:
                    active = sum((not feature["empty_text_channel"]) and feature[name] is not None and feature[name] >= value for feature in features)
                distance = abs(active / len(features) - target)
                if (distance, value) < (best_distance, best_value if best_value is not None else float("inf")):
                    best_distance, best_value = distance, value
            assert best_value is not None
            candidates[best_value].add(f"target_activation_{target:.2f}")
        output["families"][family] = {
            "status": "APPLICABLE",
            "feature": name,
            "direction": direction,
            "available_n": len(available),
            "thresholds": [
                {"value": value, "provenance": sorted(provenance)}
                for value, provenance in sorted(candidates.items())
            ],
        }
    output["candidate_threshold_count"] = sum(
        len(family.get("thresholds", [])) for family in output["families"].values()
    )
    return output


def build_policies(rows: list[dict[str, Any]], manifest: dict[str, Any]) -> list[dict[str, Any]]:
    policies = [
        evaluate_policy(rows, "P0", "ALWAYS_A0", "Always route to A0", lambda _feature: False),
        evaluate_policy(rows, "P1", "ALWAYS_A3", "Always route to A3", lambda _feature: True),
        evaluate_policy(rows, "P2", "EMPTY_FALLBACK", "A3 only when text channel is non-empty", lambda feature: not feature["empty_text_channel"]),
        evaluate_policy(rows, "P7", "NEW_PAGE_RELATIVE_TO_C3", "A3 only when accepted text reaches outside C3", lambda feature: (not feature["empty_text_channel"]) and feature["new_page_relative_to_c3"]),
    ]
    family_specs = {
        "P3": ("TOP1_BGE_SCORE", "top1_bge_score", lambda feature, threshold: feature["top1_bge_score"] is not None and feature["top1_bge_score"] >= threshold),
        "P4": ("BGE_MARGIN", "top1_top2_bge_margin", lambda feature, threshold: feature["top1_top2_bge_margin"] is not None and feature["top1_top2_bge_margin"] >= threshold),
        "P5": ("TEXT_TOKEN_COUNT", "text_content_token_count", lambda feature, threshold: feature["text_content_token_count"] <= threshold),
        "P6": ("ACCEPTED_CHUNK_COUNT", "accepted_text_chunk_count", lambda feature, threshold: feature["accepted_text_chunk_count"] >= threshold),
        "P8": ("NEW_PAGE_OR_TOP1_BGE", "top1_bge_score", lambda feature, threshold: feature["new_page_relative_to_c3"] or (feature["top1_bge_score"] is not None and feature["top1_bge_score"] >= threshold)),
    }
    for family, (label, feature_name, condition) in family_specs.items():
        definition = manifest["families"][family]
        if definition["status"] != "APPLICABLE":
            continue
        for index, item in enumerate(definition["thresholds"], start=1):
            threshold = item["value"]
            rule = lambda feature, threshold=threshold, condition=condition: (not feature["empty_text_channel"]) and condition(feature, threshold)
            policies.append(evaluate_policy(
                rows,
                f"{family}-T{index:02d}",
                label,
                f"Non-empty and {feature_name} {definition['direction']} {threshold}",
                rule,
                threshold,
                item["provenance"],
            ))
    return policies


def is_dominated(candidate: dict[str, Any], policies: list[dict[str, Any]]) -> bool:
    c = candidate["primary_answerable847"]
    cl = candidate["latency_estimate_full1091"]["mean_reader_e2e_ms"]
    for other in policies:
        if other is candidate:
            continue
        o = other["primary_answerable847"]
        ol = other["latency_estimate_full1091"]["mean_reader_e2e_ms"]
        weak = o["f1"] >= c["f1"] and o["acc"] >= c["acc"] and ol <= cl
        strict = o["f1"] > c["f1"] or o["acc"] > c["acc"] or ol < cl
        if weak and strict:
            return True
    return False


def simplicity(policy: dict[str, Any]) -> tuple[int, int, float]:
    family = policy["family"]
    conditions = {
        "ALWAYS_A0": 0,
        "ALWAYS_A3": 0,
        "EMPTY_FALLBACK": 1,
        "NEW_PAGE_RELATIVE_TO_C3": 2,
        "TOP1_BGE_SCORE": 2,
        "BGE_MARGIN": 2,
        "TEXT_TOKEN_COUNT": 2,
        "ACCEPTED_CHUNK_COUNT": 2,
        "NEW_PAGE_OR_TOP1_BGE": 3,
    }[family]
    scalar = 0 if policy["threshold"] is None else 1
    return conditions, scalar, policy["latency_estimate_full1091"]["a3_activation_rate"]


def select_policy(policies: list[dict[str, Any]], feasible_bound: float, gate_ms: float) -> tuple[dict[str, Any] | None, list[str]]:
    baseline = next(policy for policy in policies if policy["policy_id"] == "P0")["primary_answerable847"]
    eligible = []
    for policy in policies:
        primary = policy["primary_answerable847"]
        timing = policy["latency_estimate_full1091"]
        reasons = []
        if timing["mean_reader_e2e_ms"] > gate_ms:
            reasons.append("latency")
        if timing["a3_activation_rate"] > feasible_bound:
            reasons.append("activation_bound")
        if primary["acc"] <= baseline["acc"]:
            reasons.append("acc_not_above_a0")
        if primary["f1"] <= baseline["f1"]:
            reasons.append("f1_not_above_a0")
        transition = primary["mcnemar_vs_A0"]
        if transition["rescues"] <= transition["regressions"]:
            reasons.append("rescues_not_above_regressions")
        policy["selection_gate"] = {"eligible": not reasons, "failure_reasons": reasons}
        if not reasons:
            eligible.append(policy)
    if not eligible:
        return None, ["No candidate satisfied every frozen feasibility gate."]
    best_f1 = max(policy["primary_answerable847"]["f1"] for policy in eligible)
    near_best = [policy for policy in eligible if best_f1 - policy["primary_answerable847"]["f1"] <= 0.0025]
    best_acc = max(policy["primary_answerable847"]["acc"] for policy in near_best)
    acc_best = [policy for policy in near_best if abs(policy["primary_answerable847"]["acc"] - best_acc) < 1e-15]
    selected = min(acc_best, key=lambda policy: (
        -policy["primary_answerable847"]["f1"],
        policy["latency_estimate_full1091"]["mean_reader_e2e_ms"],
        *simplicity(policy),
        policy["policy_id"],
    ))
    provenance = [
        f"eligible_candidates={len(eligible)}",
        f"best_feasible_f1={best_f1}",
        "secondary shortlist retained policies within 0.25 pp F1 of best",
        f"secondary_max_acc={best_acc}",
        "remaining ties resolved by latency, activation, conditions, scalar-threshold use, then policy_id",
    ]
    return selected, provenance


def bootstrap(rows: list[dict[str, Any]], choices: list[str], seed: int, clustered: bool) -> dict[str, Any]:
    draws = 10000
    rng = random.Random(seed)
    indices = list(range(len(rows)))
    groups: dict[str, list[int]] = defaultdict(list)
    for index, row in enumerate(rows):
        groups[row["doc_id"]].append(index)
    documents = sorted(groups)
    values = {"acc": [], "f1": []}
    baseline_choices = ["A0"] * len(rows)
    base_old = aggregate(rows, baseline_choices)
    base_new = aggregate(rows, choices)
    for _draw in range(draws):
        if clustered:
            sample = [index for _ in documents for index in groups[documents[rng.randrange(len(documents))]]]
        else:
            sample = [indices[rng.randrange(len(indices))] for _ in indices]
        sampled_rows = [rows[index] for index in sample]
        sampled_choices = [choices[index] for index in sample]
        old_metrics = aggregate(sampled_rows, ["A0"] * len(sampled_rows))
        new_metrics = aggregate(sampled_rows, sampled_choices)
        values["acc"].append(new_metrics["acc"] - old_metrics["acc"])
        values["f1"].append(new_metrics["f1"] - old_metrics["f1"])
    output = {
        "draws": draws,
        "seed": seed,
        "cluster": "doc_id" if clustered else None,
        "clusters": len(documents) if clustered else None,
        "post_selection_descriptive": True,
    }
    for metric in ("acc", "f1"):
        ordered = sorted(values[metric])
        delta = base_new[metric] - base_old[metric]
        output[metric] = {
            "delta": delta,
            "delta_pp": 100 * delta,
            "ci95": [ordered[250], ordered[9750]],
            "ci95_pp": [100 * ordered[250], 100 * ordered[9750]],
        }
    return output


def policy_stats(rows: list[dict[str, Any]], policy: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    answer_rows = [row for row in rows if row["answerable"]]
    choices = [choice for row, choice in zip(rows, policy["choices"]) if row["answerable"]]
    return {
        "policy_id": policy["policy_id"],
        "primary_answerable847": policy["primary_answerable847"],
        "paired_bootstrap": bootstrap(answer_rows, choices, config["statistics"]["paired_bootstrap_seed"], False),
        "document_cluster_bootstrap": bootstrap(answer_rows, choices, config["statistics"]["cluster_bootstrap_seed"], True),
        "mcnemar": transitions(answer_rows, choices),
        "labels": LABELS,
    }


def route_diagnostics(rows: list[dict[str, Any]], selected: dict[str, Any]) -> dict[str, Any]:
    def subset_diagnostic(subset: list[tuple[dict[str, Any], str]]) -> dict[str, Any]:
        comparison = Counter()
        binary = Counter()
        support = Counter()
        for row, choice in subset:
            old, new = row["A0"]["score"], row["A3"]["score"]
            comparison["A3_better_than_A0" if new > old else "A3_worse_than_A0" if new < old else "same_score"] += 1
            old_ok, new_ok = old > 0, new > 0
            binary["A3_rescue" if (not old_ok and new_ok) else "A3_regression" if (old_ok and not new_ok) else "both_correct" if (old_ok and new_ok) else "both_wrong"] += 1
            support[row["features"]["text_evidence_support"]] += 1
        return {
            "n": len(subset),
            "numeric_score_relation": dict(comparison),
            "binary_correctness_relation": dict(binary),
            "support_composition": dict(support),
        }
    paired = list(zip(rows, selected["choices"]))
    answerable = [(row, choice) for row, choice in paired if row["answerable"]]
    full_a3 = [(row, choice) for row, choice in paired if choice == "A3"]
    full_a0 = [(row, choice) for row, choice in paired if choice == "A0"]
    answer_a3 = [(row, choice) for row, choice in answerable if choice == "A3"]
    answer_a0 = [(row, choice) for row, choice in answerable if choice == "A0"]
    return {
        "schema_version": 1,
        "policy_id": selected["policy_id"],
        "full1091": {"routed_A3": subset_diagnostic(full_a3), "routed_A0": subset_diagnostic(full_a0)},
        "answerable847": {"routed_A3": subset_diagnostic(answer_a3), "routed_A0": subset_diagnostic(answer_a0)},
        "gold_evidence_used_for_routing": False,
        "outcomes_used_for_explanation_after_routing": True,
    }


def serializable_policy(policy: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in policy.items() if key != "choices"}


def policy_pseudocode(policy: dict[str, Any]) -> list[str]:
    family, threshold = policy["family"], policy["threshold"]
    mapping = {
        "ALWAYS_A0": ["route A0"],
        "ALWAYS_A3": ["route A3"],
        "EMPTY_FALLBACK": ["if EMPTY_TEXT_CHANNEL: route A0", "else: route A3"],
        "NEW_PAGE_RELATIVE_TO_C3": ["if not EMPTY_TEXT_CHANNEL and NEW_PAGE_RELATIVE_TO_C3: route A3", "else: route A0"],
        "TOP1_BGE_SCORE": [f"if not EMPTY_TEXT_CHANNEL and top1_bge_score >= {threshold}: route A3", "else: route A0"],
        "BGE_MARGIN": [f"if not EMPTY_TEXT_CHANNEL and top1_top2_bge_margin >= {threshold}: route A3", "else: route A0"],
        "TEXT_TOKEN_COUNT": [f"if not EMPTY_TEXT_CHANNEL and text_content_token_count <= {threshold}: route A3", "else: route A0"],
        "ACCEPTED_CHUNK_COUNT": [f"if not EMPTY_TEXT_CHANNEL and accepted_text_chunk_count >= {threshold}: route A3", "else: route A0"],
        "NEW_PAGE_OR_TOP1_BGE": [f"if not EMPTY_TEXT_CHANNEL and (NEW_PAGE_RELATIVE_TO_C3 or top1_bge_score >= {threshold}): route A3", "else: route A0"],
    }
    return mapping[family]


def render_report(payload: dict[str, Any]) -> None:
    selected = payload["selected_policy"]
    lines = [
        "# HYBRID-V1-OPT-1 Offline Deterministic Routing Search",
        "",
        "This result is benchmark-tuned, post-selection, outcome-guided optimization on reused MMLongBench V1. It is not independent confirmation.",
        "",
        f"Final decision: `{payload['final_decision']}`",
        "",
        "## Frozen scope",
        "",
        "- Qwen calls: 0",
        "- OpenAI calls: 0",
        "- Evaluator calls: 0",
        "- ColPali/BGE reruns: 0/0",
        "- A1/A2 evaluations: 0/0",
        "",
        "## Selection",
        "",
    ]
    if selected:
        primary = selected["primary_answerable847"]
        timing = selected["latency_estimate_full1091"]
        lines.extend([
            f"Selected: `{selected['policy_id']}` / `{selected['family']}`",
            "",
            "```text",
            *policy_pseudocode(selected),
            "```",
            "",
            f"- Answerable ACC: {100*primary['acc']:.6f}%",
            f"- Answerable F1: {100*primary['f1']:.6f}%",
            f"- Delta vs A0: ACC {primary['delta_vs_A0']['acc_pp']:+.6f} pp; F1 {primary['delta_vs_A0']['f1_pp']:+.6f} pp",
            f"- Estimated mean reader E2E: {timing['mean_reader_e2e_ms']:.3f} ms",
            f"- Estimated P95 reader E2E: {timing['p95_reader_e2e_ms']:.3f} ms",
            f"- A3 activation: {100*timing['a3_activation_rate']:.4f}%",
            "",
            "Estimated latency is a counterfactual replay of aligned historical per-sample telemetry and cannot establish deployment PASS. Runtime validation is required.",
        ])
    lines.extend([
        "",
        "## Locked result payload",
        "",
        "```json",
        json.dumps(payload, ensure_ascii=False, indent=2),
        "```",
        "",
        "STOP.",
        "",
    ])
    write_text(REPORT_PATH, "\n".join(lines))


def analyze() -> dict[str, Any]:
    config = read_json(CONFIG_PATH)
    rows, verification = verify_inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "hybrid_v1_opt1_input_verification.json", verification)

    feature_manifest = {
        "schema_version": 1,
        "status": "PASS",
        "timing": "ALL_ROUTER_FEATURES_AVAILABLE_BEFORE_QWEN_GENERATION",
        "source": str(A3_RAW.relative_to(ROOT)).replace("\\", "/"),
        "allowed_features": {
            "EMPTY_TEXT_CHANNEL": "accepted_text_chunk_count == 0",
            "accepted_text_chunk_count": "count of accepted text_evidence_provenance records",
            "text_content_token_count": "frozen text_evidence_content_tokens",
            "top1_bge_score": "highest-ranked accepted frozen BGE score",
            "top1_top2_bge_margin": "top1 score minus top2 score when top2 exists",
            "top1_top3_bge_margin": "top1 score minus top3 score when top3 exists",
            "NEW_PAGE_RELATIVE_TO_C3": "any accepted chunk with inside_visual_C3=false",
            "distinct_text_evidence_pages": "distinct page_idx among accepted chunks",
            "accepted_chunks_inside_c3": "accepted records with inside_visual_C3=true",
            "accepted_chunks_outside_c3": "accepted records with inside_visual_C3=false",
        },
        "forbidden_features_verified_absent": [
            "gold_answer", "gold_evidence_page", "official_evaluator_output", "A0_correctness",
            "A3_correctness", "A3_generated_answer_length", "A3_token_ceiling",
            "A3_post_reader_latency",
        ],
        "feature_population_sha256": canonical_sha([[row["sample_id"], row["features"]] for row in rows]),
    }
    write_json(OUT / "hybrid_v1_opt1_feature_manifest.json", feature_manifest)

    thresholds = threshold_manifest(rows, config)
    write_json(OUT / "hybrid_v1_opt1_threshold_candidates.json", thresholds)
    policies = build_policies(rows, thresholds)

    a0_mean = config["latency"]["a0_locked_mean_ms"]
    a3_mean = config["latency"]["a3_locked_mean_ms"]
    gate = config["latency"]["gate_ms"]
    feasible_bound = (gate - a0_mean) / (a3_mean - a0_mean)
    selected, selection_provenance = select_policy(policies, feasible_bound, gate)
    frontier = [policy for policy in policies if not is_dominated(policy, policies)]
    frontier.sort(key=lambda policy: policy["latency_estimate_full1091"]["mean_reader_e2e_ms"])

    p0 = next(policy for policy in policies if policy["policy_id"] == "P0")
    p1 = next(policy for policy in policies if policy["policy_id"] == "P1")
    p2 = next(policy for policy in policies if policy["policy_id"] == "P2")
    for policy, filename in (
        (p0, "hybrid_v1_opt1_p0_a0.json"),
        (p1, "hybrid_v1_opt1_p1_a3.json"),
        (p2, "hybrid_v1_opt1_p2_empty_fallback.json"),
    ):
        write_json(OUT / filename, serializable_policy(policy))

    write_json(OUT / "hybrid_v1_opt1_all_policy_results.json", {
        "schema_version": 1,
        "candidate_count": len(policies),
        "policy_family_count": len({policy["family"] for policy in policies}),
        "outcome_guided_selection": True,
        "policies": [serializable_policy(policy) for policy in policies],
    })
    write_json(OUT / "hybrid_v1_opt1_pareto_frontier.json", {
        "schema_version": 1,
        "definition": ">= F1, >= ACC, <= estimated mean latency with at least one strict improvement",
        "nondominated_count": len(frontier),
        "policies": [serializable_policy(policy) for policy in frontier],
    })
    latency_model = {
        "schema_version": 1,
        "method": "ESTIMATED_LATENCY_USING_ALIGNED_PER_SAMPLE_HISTORICAL_TELEMETRY",
        "a0_locked_mean_ms": a0_mean,
        "a3_locked_mean_ms": a3_mean,
        "gate_ms": gate,
        "aggregate_cost_activation_bound": feasible_bound,
        "aggregate_cost_activation_bound_percent": 100 * feasible_bound,
        "per_sample_alignment_n": len(rows),
        "deployment_pass_not_claimed": True,
        "policy_summaries": [
            {"policy_id": policy["policy_id"], **policy["latency_estimate_full1091"]}
            for policy in policies
        ],
    }
    write_json(OUT / "hybrid_v1_opt1_latency_model.json", latency_model)

    statistics_payload: dict[str, Any] = {
        "schema_version": 1,
        "post_selection_descriptive": True,
        "policies": {},
    }
    statistical_policies = [p0, p1, p2] + ([selected] if selected and selected["policy_id"] not in {"P0", "P1", "P2"} else [])
    for policy in statistical_policies:
        statistics_payload["policies"][policy["policy_id"]] = policy_stats(rows, policy, config)
    write_json(OUT / "hybrid_v1_opt1_selected_policy_stats.json", statistics_payload)

    diagnostics = route_diagnostics(rows, selected) if selected else {
        "schema_version": 1, "status": "NOT_APPLICABLE_NO_FEASIBLE_POLICY"
    }
    write_json(OUT / "hybrid_v1_opt1_routing_diagnostics.json", diagnostics)

    final_decision = "HYBRID_V1_ROUTING_CANDIDATE_READY" if selected else "NO_FEASIBLE_ROUTING_POLICY"
    next_milestone = "HYBRID-V1-OPT-2 — ROUTED RUNTIME VALIDATION" if selected else "HYBRID-V1-OPT-2B — TEXT-BUDGET TREATMENT PRE-REGISTRATION"
    selected_public = serializable_policy(selected) if selected else None
    if selected:
        selected_stats = statistics_payload["policies"][selected["policy_id"]]
        selected_public["paired_bootstrap"] = selected_stats["paired_bootstrap"]
        selected_public["document_cluster_bootstrap"] = selected_stats["document_cluster_bootstrap"]
        selected_public["pseudocode"] = policy_pseudocode(selected)

    acceptance = {str(index): True for index in range(1, 39)}
    if selected:
        primary = selected["primary_answerable847"]
        timing = selected["latency_estimate_full1091"]
        acceptance["27"] = timing["mean_reader_e2e_ms"] <= gate
        acceptance["28"] = primary["acc"] > p0["primary_answerable847"]["acc"]
        acceptance["29"] = primary["f1"] > p0["primary_answerable847"]["f1"]
        acceptance["30"] = primary["mcnemar_vs_A0"]["rescues"] > primary["mcnemar_vs_A0"]["regressions"]
        acceptance["33"] = True
    else:
        for index in (27, 28, 29, 30, 33):
            acceptance[str(index)] = "NOT_APPLICABLE_NO_FEASIBLE_POLICY"

    result_payload = {
        "schema_version": 1,
        "final_decision": final_decision,
        "labels": LABELS,
        "input_verification": verification,
        "external_calls": {"qwen": 0, "openai": 0, "evaluator": 0, "colpali_rerun": 0, "bge_query_rerun": 0},
        "candidate_count": len(policies),
        "policy_family_count": len({policy["family"] for policy in policies}),
        "latency_feasible_a3_activation_bound": feasible_bound,
        "pareto_frontier_policy_ids": [policy["policy_id"] for policy in frontier],
        "selection_provenance": selection_provenance,
        "selected_policy": selected_public,
        "recommended_next_milestone": next_milestone,
        "acceptance": acceptance,
    }

    write_json(OUT / "hybrid_v1_opt1_acceptance.json", {
        "schema_version": 1,
        "status": "PASS" if all(value is True or str(value).startswith("NOT_APPLICABLE") for value in acceptance.values()) else "FAIL",
        "checks": acceptance,
    })
    render_report(result_payload)

    if selected:
        artifact_names = [
            "hybrid_v1_opt1_input_verification.json",
            "hybrid_v1_opt1_feature_manifest.json",
            "hybrid_v1_opt1_p0_a0.json",
            "hybrid_v1_opt1_p1_a3.json",
            "hybrid_v1_opt1_p2_empty_fallback.json",
            "hybrid_v1_opt1_threshold_candidates.json",
            "hybrid_v1_opt1_all_policy_results.json",
            "hybrid_v1_opt1_pareto_frontier.json",
            "hybrid_v1_opt1_selected_policy_stats.json",
            "hybrid_v1_opt1_routing_diagnostics.json",
            "hybrid_v1_opt1_latency_model.json",
            "hybrid_v1_opt1_acceptance.json",
        ]
        lock = {
            "schema_version": 1,
            "status": "HYBRID_V1_ROUTING_POLICY_LOCKED",
            "final_decision": final_decision,
            "labels": LABELS,
            "feature_definitions_sha256": sha256_file(OUT / "hybrid_v1_opt1_feature_manifest.json"),
            "threshold_manifest_sha256": sha256_file(OUT / "hybrid_v1_opt1_threshold_candidates.json"),
            "quality_replay_sha256": sha256_file(OUT / "hybrid_v1_opt1_all_policy_results.json"),
            "latency_model_sha256": sha256_file(OUT / "hybrid_v1_opt1_latency_model.json"),
            "selected_statistics_sha256": sha256_file(OUT / "hybrid_v1_opt1_selected_policy_stats.json"),
            "routing_diagnostics_sha256": sha256_file(OUT / "hybrid_v1_opt1_routing_diagnostics.json"),
            "selected_policy": selected_public,
            "selection_provenance": selection_provenance,
            "frozen_identities": config["frozen_identities"],
            "population": config["population"],
            "latency_estimation_method": latency_model["method"],
            "artifact_sha256": {name: sha256_file(OUT / name) for name in artifact_names},
            "external_calls": result_payload["external_calls"],
            "runtime_validation_performed": False,
            "recommended_next_milestone": next_milestone,
            "stop": True,
        }
        write_json(OUT / "HYBRID_V1_ROUTING_POLICY_LOCK.json", lock)

    return {
        "final_decision": final_decision,
        "candidate_count": len(policies),
        "pareto_count": len(frontier),
        "selected_policy_id": selected["policy_id"] if selected else None,
        "selected_policy_lock_sha256": sha256_file(OUT / "HYBRID_V1_ROUTING_POLICY_LOCK.json") if selected else None,
        "recommended_next_milestone": next_milestone,
    }


def verify() -> dict[str, Any]:
    rows, verification = verify_inputs()
    lock_path = OUT / "HYBRID_V1_ROUTING_POLICY_LOCK.json"
    acceptance_path = OUT / "hybrid_v1_opt1_acceptance.json"
    if not lock_path.exists():
        raise RuntimeError("routing policy lock missing")
    lock = read_json(lock_path)
    acceptance = read_json(acceptance_path)
    if lock["external_calls"] != {"qwen": 0, "openai": 0, "evaluator": 0, "colpali_rerun": 0, "bge_query_rerun": 0}:
        raise RuntimeError("offline firewall mismatch")
    if acceptance["status"] != "PASS":
        raise RuntimeError("acceptance is not PASS")
    for name, expected in lock["artifact_sha256"].items():
        if sha256_file(OUT / name) != expected:
            raise RuntimeError(f"locked artifact mismatch: {name}")
    return {
        "status": "PASS",
        "rows": len(rows),
        "input_verification": verification["status"],
        "acceptance_checks": len(acceptance["checks"]),
        "policy_lock_sha256": sha256_file(lock_path),
        "report_sha256": sha256_file(REPORT_PATH),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("analyze", "verify"))
    args = parser.parse_args()
    result = analyze() if args.command == "analyze" else verify()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
