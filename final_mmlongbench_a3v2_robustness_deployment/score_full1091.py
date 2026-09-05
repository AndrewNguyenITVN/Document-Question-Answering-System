from __future__ import annotations

import hashlib
import json
import math
import os
import random
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "QUALITY_ANALYSIS_CONFIG.json"
MANIFEST_PATH = HERE / "FULL1091_POPULATION_MANIFEST.json"
QA_RAW_PATH = HERE / "A3_V2_FULL1091_QA_RAW.jsonl"
QA_RAW_LOCK_PATH = HERE / "A3_V2_FULL1091_RAW_LOCK.json"
EVALUATOR_RAW_PATH = HERE / "A3_V2_EVALUATOR_RAW.jsonl"
EVALUATOR_TRANSPORT_PATH = HERE / "A3_V2_EVALUATOR_TRANSPORT.jsonl"
EVALUATOR_RAW_LOCK_PATH = HERE / "A3_V2_EVALUATOR_RAW_LOCK.json"
SAMPLES_PATH = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
SCORER_PATH = ROOT / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
PROMPT_PATH = ROOT / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
A0_PATH = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs" / "bfull_q3_evaluated_predictions.jsonl"
A3_PATH = ROOT / "hybrid_v1_p1_stage_b" / "outputs" / "hybrid_v1_a3_official_evaluated.jsonl"
EVALUATED_PATH = HERE / "A3_V2_FULL1091_EVALUATED.jsonl"
METRICS_PATH = HERE / "FULL1091_QUALITY_METRICS.json"
EVALUATED_LOCK_PATH = HERE / "A3_V2_FULL1091_EVALUATED_LOCK.json"

EXPECTED_BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
EXPECTED_EVALUATOR_MODEL = "gpt-4o-2024-08-06"
EXPECTED_A3_RAW_SHA = "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e"
EXPECTED_A3_RAW_PATH = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_a3_raw.jsonl"
SCIENTIFIC_SCOPE = [
    "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS",
    "RETROSPECTIVE_ROBUSTNESS_ANALYSIS_ON_REUSED_POPULATION",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_TUNING",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(f"FAIL CLOSED: {message}")


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.replace(temporary, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def committed_bytes(commit: str, path: Path) -> bytes:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    return subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)


def score_answer(gold: str, prediction: str, answer_format: str) -> float:
    source = str(ROOT / "b1_m3docrag_test" / "src")
    if source not in sys.path:
        sys.path.insert(0, source)
    from b1_m3docrag.answer_eval import score_answer as frozen_score_answer

    return float(frozen_score_answer(gold, prediction, answer_format))


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(row["score"] for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row["extracted_answer"] != "Not answerable"]
    numerator = sum(row["score"] for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def mcnemar(old: list[dict[str, Any]], new: list[dict[str, Any]]) -> dict[str, Any]:
    old_correct = [row["score"] > 0 for row in old]
    new_correct = [row["score"] > 0 for row in new]
    rescues = sum(not before and after for before, after in zip(old_correct, new_correct))
    regressions = sum(before and not after for before, after in zip(old_correct, new_correct))
    both_correct = sum(before and after for before, after in zip(old_correct, new_correct))
    both_wrong = sum(not before and not after for before, after in zip(old_correct, new_correct))
    discordant = rescues + regressions
    p_value = 1.0 if discordant == 0 else min(
        1.0,
        2 * sum(math.comb(discordant, i) for i in range(min(rescues, regressions) + 1)) / (2**discordant),
    )
    return {
        "n": len(old),
        "correct_definition": "frozen official score > 0",
        "rescues": rescues,
        "regressions": regressions,
        "both_correct": both_correct,
        "both_wrong": both_wrong,
        "discordant": discordant,
        "exact_two_sided_p": p_value,
    }


def compare(old: list[dict[str, Any]], new: list[dict[str, Any]], old_label: str, population: str) -> dict[str, Any]:
    old_metrics = aggregate(old)
    new_metrics = aggregate(new)
    return {
        "population": population,
        old_label: old_metrics,
        "A3_V2": new_metrics,
        "delta_A3_V2_minus_comparator": {
            "acc": new_metrics["acc"] - old_metrics["acc"],
            "f1": new_metrics["f1"] - old_metrics["f1"],
            "acc_pp": 100 * (new_metrics["acc"] - old_metrics["acc"]),
            "f1_pp": 100 * (new_metrics["f1"] - old_metrics["f1"]),
        },
        "mcnemar": mcnemar(old, new),
    }


def bootstrap(
    old: list[dict[str, Any]],
    new: list[dict[str, Any]],
    seed: int,
    cluster: bool,
    draws: int,
) -> dict[str, Any]:
    require(len(old) == len(new) and len(old) > 0, "invalid paired bootstrap rows")
    rng = random.Random(seed)
    indices = list(range(len(old)))
    groups: dict[str, list[int]] = defaultdict(list)
    if cluster:
        for index, row in enumerate(old):
            groups[row["doc_id"]].append(index)
        docs = sorted(groups)
    values = {"acc": [], "f1": []}
    for _ in range(draws):
        if cluster:
            sampled = [index for _doc in docs for index in groups[docs[rng.randrange(len(docs))]]]
        else:
            sampled = [indices[rng.randrange(len(indices))] for _index in indices]
        old_metrics = aggregate([old[index] for index in sampled])
        new_metrics = aggregate([new[index] for index in sampled])
        values["acc"].append(new_metrics["acc"] - old_metrics["acc"])
        values["f1"].append(new_metrics["f1"] - old_metrics["f1"])
    base_old = aggregate(old)
    base_new = aggregate(new)
    result: dict[str, Any] = {
        "draws": draws,
        "seed": seed,
        "cluster": "doc_id" if cluster else None,
        "clusters": len(groups) if cluster else None,
    }
    for metric in ("acc", "f1"):
        ordered = sorted(values[metric])
        lower = ordered[int(draws * 0.025)]
        upper = ordered[int(draws * 0.975)]
        delta = base_new[metric] - base_old[metric]
        result[metric] = {
            "delta": delta,
            "delta_pp": 100 * delta,
            "ci95": [lower, upper],
            "ci95_pp": [100 * lower, 100 * upper],
        }
    return result


def classify(comparison: dict[str, Any], paired: dict[str, Any], clustered: dict[str, Any]) -> str:
    delta = comparison["delta_A3_V2_minus_comparator"]
    if delta["acc"] > 0 and delta["f1"] > 0:
        lower_bounds = [
            paired["acc"]["ci95"][0],
            paired["f1"]["ci95"][0],
            clustered["acc"]["ci95"][0],
            clustered["f1"]["ci95"][0],
        ]
        strong = all(value > 0 for value in lower_bounds) and comparison["mcnemar"]["rescues"] > comparison["mcnemar"]["regressions"]
        return "RETROSPECTIVE_GAIN_STRONG" if strong else "RETROSPECTIVE_GAIN_DIRECTIONAL"
    if delta["acc"] <= 0 and delta["f1"] <= 0:
        return "RETROSPECTIVE_NO_GAIN"
    return "RETROSPECTIVE_MIXED"


def enrich_historical(
    a0_rows: list[dict[str, Any]],
    a3_rows: list[dict[str, Any]],
    manifest_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    a0: list[dict[str, Any]] = []
    a3: list[dict[str, Any]] = []
    for index, (base, hybrid, manifest) in enumerate(zip(a0_rows, a3_rows, manifest_rows)):
        require(
            base["sample_id"] == hybrid["sample_id"] == manifest["sample_id"]
            and base["source_index"] == hybrid["source_index"] == manifest["source_index"] == index
            and base["doc_id"] == hybrid["doc_id"] == manifest["doc_id"]
            and base["question_hash"] == hybrid["question_hash"] == manifest["question_sha256"],
            f"historical comparator alignment at row {index}",
        )
        common = {
            "sample_id": base["sample_id"],
            "source_index": index,
            "doc_id": base["doc_id"],
            "answerable": base["answerable"],
            "subgroup_tags": manifest["subgroup_tags"],
            "gold_answer": base["gold_answer"],
            "gold_answer_format": base["gold_answer_format"],
        }
        require(abs(score_answer(base["gold_answer"], base["extracted_short_answer"], base["gold_answer_format"]) - base["score"]) < 1e-12, f"A0 score drift {index}")
        require(abs(score_answer(base["gold_answer"], hybrid["extracted_answer"], base["gold_answer_format"]) - hybrid["score"]) < 1e-12, f"A3 score drift {index}")
        a0.append({**common, "extracted_answer": base["extracted_short_answer"], "score": base["score"]})
        a3.append({**common, "extracted_answer": hybrid["extracted_answer"], "score": hybrid["score"]})
    return a0, a3


def verify_inputs(config: dict[str, Any]) -> tuple[list[dict[str, Any]], ...]:
    require(git("branch", "--show-current") == EXPECTED_BRANCH, "wrong branch")
    raw_commit = config["raw_evaluator_lock_commit"]
    subprocess.check_call(["git", "merge-base", "--is-ancestor", raw_commit, "HEAD"], cwd=ROOT)
    for path in (EVALUATOR_RAW_PATH, EVALUATOR_TRANSPORT_PATH, EVALUATOR_RAW_LOCK_PATH):
        require(committed_bytes(raw_commit, path) == path.read_bytes(), f"raw evaluator artifact differs from lock commit: {path.name}")

    expected = config["frozen_inputs"]
    checks = {
        "a3_v2_qwen_raw_sha256": sha_file(QA_RAW_PATH),
        "a3_v2_evaluator_raw_sha256": sha_file(EVALUATOR_RAW_PATH),
        "a3_v2_evaluator_transport_sha256": sha_file(EVALUATOR_TRANSPORT_PATH),
        "a0_evaluated_sha256": sha_file(A0_PATH),
        "a3_evaluated_sha256": sha_file(A3_PATH),
        "answer_scorer_sha256": sha_file(SCORER_PATH),
        "extraction_prompt_sha256": sha_file(PROMPT_PATH),
    }
    require(checks == expected, f"frozen hash mismatch: {checks}")
    require(sha_file(EXPECTED_A3_RAW_PATH) == EXPECTED_A3_RAW_SHA, "historical A3 raw hash mismatch")
    require(sha_file(SAMPLES_PATH) == config["population"]["samples_json_sha256"], "samples hash mismatch")
    require(sha_file(MANIFEST_PATH) == config["population"]["full1091_population_manifest_sha256"], "population manifest hash mismatch")

    raw_lock = read_json(EVALUATOR_RAW_LOCK_PATH)
    qa_lock = read_json(QA_RAW_LOCK_PATH)
    require(raw_lock["status"] == "A3_V2_EXTERNAL_EXTRACTION_RAW_LOCKED_BEFORE_LOCAL_GOLD_SCORING", "external raw lock status")
    require(raw_lock["gold_loaded"] is False and raw_lock["protocol_violation"] is False, "external firewall violation")
    require(qa_lock["raw_sha256"] == expected["a3_v2_qwen_raw_sha256"], "Qwen raw lock mismatch")

    manifest = read_json(MANIFEST_PATH)["rows"]
    qa_raw = read_jsonl(QA_RAW_PATH)
    evaluator = read_jsonl(EVALUATOR_RAW_PATH)
    a0 = read_jsonl(A0_PATH)
    a3 = read_jsonl(A3_PATH)
    require(all(len(rows) == 1091 for rows in (manifest, qa_raw, evaluator, a0, a3)), "row count mismatch")
    require(sum(row["answerable"] for row in manifest) == 847, "answerable composition mismatch")
    require(len({row["doc_id"] for row in manifest}) == 135, "document composition mismatch")
    require(all(row["returned_model"] == EXPECTED_EVALUATOR_MODEL and row["parser_status"] == "PASS" for row in evaluator), "evaluator output identity")
    require(all(not row["manual_edit"] and not row["quality_retry"] and not row["gold_loaded"] for row in evaluator), "evaluator row protocol")
    return manifest, qa_raw, evaluator, a0, a3


def main() -> None:
    require(not EVALUATED_PATH.exists() and not METRICS_PATH.exists() and not EVALUATED_LOCK_PATH.exists(), "quality output already exists")
    config = read_json(CONFIG_PATH)
    manifest, qa_raw, evaluator, a0_source, a3_source = verify_inputs(config)

    # Gold is intentionally loaded only after the committed raw-extraction firewall passes.
    samples = read_json(SAMPLES_PATH)
    require(len(samples) == 1091, "gold dataset row count")
    a0, a3 = enrich_historical(a0_source, a3_source, manifest)

    evaluated: list[dict[str, Any]] = []
    for index, (sample, population, raw, extracted, base) in enumerate(zip(samples, manifest, qa_raw, evaluator, a0_source)):
        require(
            population["source_index"] == raw["source_index"] == extracted["source_index"] == index
            and population["sample_id"] == raw["sample_id"] == extracted["sample_id"] == base["sample_id"]
            and sample["doc_id"] == population["doc_id"] == raw["doc_id"] == extracted["doc_id"]
            and sha_text(sample["question"]) == population["question_sha256"] == extracted["question_sha256"],
            f"A3-V2/gold alignment at row {index}",
        )
        require(sample["answer"] == base["gold_answer"] and sample["answer_format"] == base["gold_answer_format"], f"gold identity drift {index}")
        score = score_answer(sample["answer"], extracted["extracted_answer"], sample["answer_format"])
        evaluated.append(
            {
                "sample_id": population["sample_id"],
                "source_index": index,
                "doc_id": population["doc_id"],
                "answerable": population["answerable"],
                "subgroup_tags": population["subgroup_tags"],
                "question_sha256": population["question_sha256"],
                "raw_qwen_output_sha256": extracted["raw_qwen_output_sha256"],
                "gold_answer": sample["answer"],
                "gold_answer_format": sample["answer_format"],
                "extracted_answer": extracted["extracted_answer"],
                "score": score,
                "score_positive": score > 0,
                "request_identity": extracted["request_identity"],
                "response_identity": extracted["response_identity"],
                "evaluator_model": extracted["returned_model"],
                "prompt_sha256": extracted["prompt_sha256"],
                "score_answer_sha256": config["frozen_inputs"]["answer_scorer_sha256"],
            }
        )
    write_jsonl(EVALUATED_PATH, evaluated)

    populations = {
        "answerable847": [index for index, row in enumerate(evaluated) if row["answerable"]],
        "full1091": list(range(1091)),
        "unanswerable244": [index for index, row in enumerate(evaluated) if not row["answerable"]],
    }
    require({key: len(value) for key, value in populations.items()} == {"answerable847": 847, "full1091": 1091, "unanswerable244": 244}, "population slices")
    arms = {
        "A0_C3_QWEN3": a0,
        "A3_FLAT_TEXT_HYBRID": a3,
        "A3_V2_STRUCTURE_RERANK": evaluated,
    }
    arm_metrics = {
        arm: {population: aggregate([rows[index] for index in indices]) for population, indices in populations.items()}
        for arm, rows in arms.items()
    }

    seeds = config["statistics"]["seeds"]
    draws = config["statistics"]["bootstrap_draws"]
    comparisons: dict[str, Any] = {}
    seed_prefixes = {"A0_C3_QWEN3": "a0", "A3_FLAT_TEXT_HYBRID": "a3"}
    for comparator, prefix in seed_prefixes.items():
        old = arms[comparator]
        answerable_indices = populations["answerable847"]
        full_indices = populations["full1091"]
        old_answerable = [old[index] for index in answerable_indices]
        new_answerable = [evaluated[index] for index in answerable_indices]
        old_full = [old[index] for index in full_indices]
        new_full = [evaluated[index] for index in full_indices]
        answerable_comparison = compare(old_answerable, new_answerable, comparator, "answerable847")
        answerable_paired = bootstrap(old_answerable, new_answerable, seeds[f"{prefix}_answerable_paired"], False, draws)
        answerable_cluster = bootstrap(old_answerable, new_answerable, seeds[f"{prefix}_answerable_document_cluster"], True, draws)
        full_comparison = compare(old_full, new_full, comparator, "full1091")
        full_paired = bootstrap(old_full, new_full, seeds[f"{prefix}_full_paired"], False, draws)
        full_cluster = bootstrap(old_full, new_full, seeds[f"{prefix}_full_document_cluster"], True, draws)
        comparisons[comparator] = {
            "classification": classify(answerable_comparison, answerable_paired, answerable_cluster),
            "answerable847": answerable_comparison,
            "answerable847_statistics": {"paired_bootstrap": answerable_paired, "document_cluster_bootstrap": answerable_cluster},
            "full1091": full_comparison,
            "full1091_statistics": {"paired_bootstrap": full_paired, "document_cluster_bootstrap": full_cluster},
            "unanswerable244": compare(
                [old[index] for index in populations["unanswerable244"]],
                [evaluated[index] for index in populations["unanswerable244"]],
                comparator,
                "unanswerable244_diagnostic",
            ),
        }

    subgroup_results: dict[str, Any] = {}
    for tag in config["subgroups"]:
        indices = [index for index, row in enumerate(evaluated) if row["answerable"] and tag in row["subgroup_tags"]]
        subgroup_results[tag] = {
            "n": len(indices),
            "nonexclusive": True,
            "arm_metrics": {arm: aggregate([rows[index] for index in indices]) for arm, rows in arms.items()},
            "A3_V2_vs_A0": compare([a0[index] for index in indices], [evaluated[index] for index in indices], "A0_C3_QWEN3", tag),
            "A3_V2_vs_A3": compare([a3[index] for index in indices], [evaluated[index] for index in indices], "A3_FLAT_TEXT_HYBRID", tag),
        }

    ceiling_results: dict[str, Any] = {}
    for hit, label in ((True, "A3_V2_TOKEN_CEILING_HIT"), (False, "A3_V2_NO_TOKEN_CEILING_HIT")):
        indices = [index for index, row in enumerate(qa_raw) if row["answerable"] and bool(row["token_ceiling_hit"]) == hit]
        ceiling_results[label] = {
            "n": len(indices),
            "descriptive_only": True,
            "arm_metrics": {arm: aggregate([rows[index] for index in indices]) for arm, rows in arms.items()},
            "A3_V2_vs_A0": compare([a0[index] for index in indices], [evaluated[index] for index in indices], "A0_C3_QWEN3", label),
            "A3_V2_vs_A3": compare([a3[index] for index in indices], [evaluated[index] for index in indices], "A3_FLAT_TEXT_HYBRID", label),
        }

    transport = read_jsonl(EVALUATOR_TRANSPORT_PATH)
    evaluator_usage = {
        "prompt_tokens": sum((row.get("usage") or {}).get("prompt_tokens", 0) for row in evaluator),
        "completion_tokens": sum((row.get("usage") or {}).get("completion_tokens", 0) for row in evaluator),
        "total_tokens": sum((row.get("usage") or {}).get("total_tokens", 0) for row in evaluator),
    }
    metrics = {
        "schema_version": 1,
        "status": "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS_COMPLETE",
        "created_utc": utc_now(),
        "scientific_scope": SCIENTIFIC_SCOPE,
        "raw_evaluator_lock_commit": config["raw_evaluator_lock_commit"],
        "population": config["population"],
        "arm_metrics": arm_metrics,
        "comparisons": comparisons,
        "subgroups_answerable_nonexclusive": subgroup_results,
        "token_ceiling_answerable_diagnostic": ceiling_results,
        "external_evaluator": {
            "model": EXPECTED_EVALUATOR_MODEL,
            "unique_payloads": 1091,
            "total_attempts": sum(row["event"] == "request_started" for row in transport),
            "transport_failures": sum(row["event"] == "request_failed" for row in transport),
            "transport_retries": sum(row["event"] == "request_started" for row in transport) - 1091,
            "successful_responses": sum(row["event"] == "response_received" for row in transport),
            "maximum_attempts_per_payload": max(row["attempt_count"] for row in evaluator),
            "manual_edits": 0,
            "quality_retries": 0,
            "usage": evaluator_usage,
        },
        "input_sha256": {
            **config["frozen_inputs"],
            "quality_analysis_config_sha256": sha_file(CONFIG_PATH),
            "quality_analysis_script_sha256": sha_file(Path(__file__)),
        },
        "output_sha256": {"A3_V2_FULL1091_EVALUATED.jsonl": sha_file(EVALUATED_PATH)},
        "gold_loaded_only_after_raw_lock_commit_verified": True,
        "external_calls_during_local_scoring": 0,
        "independent_confirmation_state_unchanged": "INDEPENDENT_A3_V2_CONFIRMED",
        "quality_research": "STOP",
        "no_A3_V3": True,
    }
    write_json(METRICS_PATH, metrics)
    evaluated_lock = {
        "schema_version": 1,
        "status": "A3_V2_FULL1091_EVALUATION_AND_ANALYSIS_LOCKED",
        "created_utc": utc_now(),
        "scientific_scope": SCIENTIFIC_SCOPE,
        "rows": 1091,
        "unique_samples": len({row["sample_id"] for row in evaluated}),
        "answerable": 847,
        "unanswerable": 244,
        "documents": 135,
        "parser_failures": 0,
        "manual_edits": 0,
        "quality_retries": 0,
        "raw_evaluator_lock_commit": config["raw_evaluator_lock_commit"],
        "raw_evaluator_lock_sha256": sha_file(EVALUATOR_RAW_LOCK_PATH),
        "evaluated_sha256": sha_file(EVALUATED_PATH),
        "metrics_sha256": sha_file(METRICS_PATH),
        "scorer_sha256": sha_file(SCORER_PATH),
        "quality_analysis_script_sha256": sha_file(Path(__file__)),
        "gold_loaded_after_raw_lock": True,
        "raw_predictions_locked_before_scoring": True,
        "interpretation_calculated_before_lock": True,
        "lock_semantics": "Evaluated rows and deterministic retrospective analysis are locked together; the external-evaluator raw artifact was committed before any local gold scoring.",
    }
    write_json(EVALUATED_LOCK_PATH, evaluated_lock)
    print(
        json.dumps(
            {
                "status": evaluated_lock["status"],
                "A3_V2": arm_metrics["A3_V2_STRUCTURE_RERANK"],
                "vs_A0": comparisons["A0_C3_QWEN3"]["classification"],
                "vs_A3": comparisons["A3_FLAT_TEXT_HYBRID"]["classification"],
                "evaluated_sha256": evaluated_lock["evaluated_sha256"],
                "metrics_sha256": evaluated_lock["metrics_sha256"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
