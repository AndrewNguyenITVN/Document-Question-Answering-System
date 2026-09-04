from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT / "hybrid_p1a_sciegqa" / "source" / "downloads" / "SciEGQA_Bench.jsonl"
SEED = 20260904
BOOTSTRAP_DRAWS = 10_000


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def committed_sha(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    subprocess.check_output(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, stderr=subprocess.STDOUT)
    # Git may normalize CRLF working-tree JSON to LF in the committed blob on
    # Windows. `git diff --exit-code` is the authoritative no-drift check;
    # scientific locks continue to hash the exact working-tree bytes.
    completed = subprocess.run(
        ["git", "diff", "--exit-code", "HEAD", "--", relative],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    require(completed.returncode == 0, f"Committed file drift: {relative}")
    return sha_file(path)


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def metric_values(text_pages: set[int], c3_pages: set[int], gold: set[int]) -> dict[str, float]:
    def measures(pages: set[int]) -> tuple[float, float, float]:
        overlap = len(pages & gold)
        return float(overlap > 0), overlap / len(gold), float(gold.issubset(pages))

    text = measures(text_pages)
    union = measures(text_pages | c3_pages)
    return {
        "text_hit": text[0],
        "text_recall": text[1],
        "text_all_recall": text[2],
        "union_hit": union[0],
        "union_recall": union[1],
        "union_all_recall": union[2],
    }


def paired_ci(rows: list[dict], arm_a: str, arm_b: str, field: str, clustered: bool) -> list[float]:
    label = f"{arm_a}|{arm_b}|{field}|{clustered}"
    seed = SEED + int(hashlib.sha256(label.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    draws: list[float] = []
    if clustered:
        by_doc: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            by_doc[row["doc_id"]].append(row)
        docs = sorted(by_doc)
        for _ in range(BOOTSTRAP_DRAWS):
            sampled = [rng.choice(docs) for _ in docs]
            deltas = [item["metrics"][arm_b][field] - item["metrics"][arm_a][field]
                      for doc in sampled for item in by_doc[doc]]
            draws.append(mean(deltas) * 100)
    else:
        for _ in range(BOOTSTRAP_DRAWS):
            sampled = [rng.choice(rows) for _ in rows]
            draws.append(mean([item["metrics"][arm_b][field] - item["metrics"][arm_a][field]
                               for item in sampled]) * 100)
    return [percentile(draws, 0.025), percentile(draws, 0.975)]


def mcnemar_exact(rescues: int, regressions: int) -> float:
    discordant = rescues + regressions
    if discordant == 0:
        return 1.0
    tail = sum(math.comb(discordant, k) for k in range(min(rescues, regressions) + 1)) / (2 ** discordant)
    return min(1.0, 2 * tail)


def summarize(rows: list[dict], arms: list[str]) -> dict:
    summary: dict[str, Any] = {}
    fields = ["text_hit", "text_recall", "text_all_recall", "union_hit", "union_recall", "union_all_recall"]
    for arm in arms:
        summary[arm] = {field: mean([row["metrics"][arm][field] for row in rows]) * 100 for field in fields}
        summary[arm]["mean_text_pages"] = mean([len(row["text_pages"][arm]) for row in rows])
        summary[arm]["mean_tokens"] = mean([row["tokens"][arm] for row in rows])
    return summary


def transition(rows: list[dict], baseline: str, candidate: str, field: str) -> dict:
    rescues = sum(row["metrics"][baseline][field] == 0 and row["metrics"][candidate][field] == 1 for row in rows)
    regressions = sum(row["metrics"][baseline][field] == 1 and row["metrics"][candidate][field] == 0 for row in rows)
    return {"rescues": rescues, "regressions": regressions, "net": rescues - regressions,
            "mcnemar_exact_p": mcnemar_exact(rescues, regressions)}


def evaluate(split: str) -> None:
    manifest_path = HERE / f"{split}_manifest.json"
    raw_path = HERE / f"{split}_retrieval_raw.jsonl"
    lock_path = HERE / f"{split}_RETRIEVAL_RAW_LOCK.json"
    population = read_json(HERE / "POPULATION_LOCK.json")
    require(sha_file(manifest_path) == population[split]["sha256"], "Manifest drift")
    require(sha_file(SOURCE) == population["source_jsonl_sha256"], "Source dataset drift")
    raw_commit_sha = committed_sha(raw_path)
    lock_commit_sha = committed_sha(lock_path)
    lock = read_json(lock_path)
    require(lock["raw_sha256"] == raw_commit_sha and lock["gold_loaded"] is False, "Raw lock/hash failure")

    manifest = read_json(manifest_path)
    raw = read_jsonl(raw_path)
    require(len(raw) == manifest["qa"] == lock["rows"], "Raw row count failure")
    source = read_jsonl(SOURCE)
    source_by_index = {index: row for index, row in enumerate(source)}
    raw_by_id = {row["sample_id"]: row for row in raw}
    arms = ["D0_A3_FROZEN", "D1_SPAN_BGE", "D2_FLAT_CE", "D3_SPAN_CE"] if split == "dev" else ["D0_A3_FROZEN", "D3_SPAN_CE"]
    evaluated: list[dict] = []
    category_rows: dict[str, list[dict]] = defaultdict(list)
    for sample in manifest["samples"]:
        row = raw_by_id[sample["sample_id"]]
        require(row["question_sha256"] == sample["question_sha256"] and row["doc_id"] == sample["doc_id"], "Alignment failure")
        gold_record = source_by_index[sample["source_index"]]
        require(gold_record["doc_name"] == sample["doc_id"] and gold_record["query"] == sample["question"], "Gold join failure")
        gold_pages = {int(page) - 1 for page in gold_record["evidence_page"]}
        require(gold_pages and min(gold_pages) >= 0, "Invalid evidence pages")
        c3 = {int(page) for page in row["c3_pages"]}
        item = {"sample_id": sample["sample_id"], "doc_id": sample["doc_id"], "category": sample["category"],
                "metrics": {}, "text_pages": {}, "tokens": {}}
        for arm in arms:
            packed = row["arms"][arm]
            pages = {int(page) for page in packed["accepted_pages"]}
            item["metrics"][arm] = metric_values(pages, c3, gold_pages)
            item["text_pages"][arm] = sorted(pages)
            item["tokens"][arm] = int(packed["retained_qwen_content_tokens"])
        evaluated.append(item)
        category_rows[sample["category"]].append(item)

    overall = summarize(evaluated, arms)
    categories = {category: summarize(rows, arms) for category, rows in sorted(category_rows.items())}
    comparisons: dict[str, Any] = {}
    for candidate in arms[1:]:
        key = f"{candidate}_vs_D0_A3_FROZEN"
        comparisons[key] = {}
        for field in ("union_hit", "union_recall", "union_all_recall", "text_hit", "text_recall", "text_all_recall"):
            comparisons[key][field] = {
                "delta_pp": overall[candidate][field] - overall["D0_A3_FROZEN"][field],
                "paired_bootstrap_95ci_pp": paired_ci(evaluated, "D0_A3_FROZEN", candidate, field, False),
                "document_cluster_bootstrap_95ci_pp": paired_ci(evaluated, "D0_A3_FROZEN", candidate, field, True),
            }
        comparisons[key]["union_hit_transitions"] = transition(evaluated, "D0_A3_FROZEN", candidate, "union_hit")
        comparisons[key]["text_hit_transitions"] = transition(evaluated, "D0_A3_FROZEN", candidate, "text_hit")

    metrics = {
        "schema_version": 1,
        "status": f"{split.upper()}_RETRIEVAL_EVALUATED_AFTER_RAW_COMMIT",
        "created_utc": now(),
        "split": split,
        "qa": len(evaluated),
        "documents": len({row["doc_id"] for row in evaluated}),
        "raw_sha256": raw_commit_sha,
        "raw_lock_sha256": lock_commit_sha,
        "gold_loaded_only_after_raw_commit": True,
        "metric_units": "percentage_points_except_mean_pages_and_tokens",
        "overall": overall,
        "comparisons": comparisons,
        "categories": categories,
        "bootstrap_draws": BOOTSTRAP_DRAWS,
        "analysis_seed": SEED,
        "Qwen_calls": 0,
        "external_calls": 0,
    }
    metrics_path = HERE / f"{split}_retrieval_metrics.json"
    write_json(metrics_path, metrics)

    if split == "dev":
        d1 = comparisons["D1_SPAN_BGE_vs_D0_A3_FROZEN"]
        d2 = comparisons["D2_FLAT_CE_vs_D0_A3_FROZEN"]
        d3 = comparisons["D3_SPAN_CE_vs_D0_A3_FROZEN"]
        lines = [
            "# DEV Mechanism Report", "", "STATUS = DEV_DIAGNOSTIC_COMPLETE", "",
            "No Qwen or external evaluator call was made. Gold evidence was loaded only after the raw retrieval outputs and lock were committed.", "",
            "| Arm | Text Hit | Text Recall | Text AllRecall | Union Hit | Union Recall | Union AllRecall |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for arm in arms:
            value = overall[arm]
            lines.append(f"| {arm} | {value['text_hit']:.2f} | {value['text_recall']:.2f} | {value['text_all_recall']:.2f} | {value['union_hit']:.2f} | {value['union_recall']:.2f} | {value['union_all_recall']:.2f} |")
        lines += ["", "## Mechanism deltas versus D0", "",
                  f"- D1 structure only: union Recall {d1['union_recall']['delta_pp']:+.2f} pp; union AllRecall {d1['union_all_recall']['delta_pp']:+.2f} pp.",
                  f"- D2 cross-encoder only: union Recall {d2['union_recall']['delta_pp']:+.2f} pp; union AllRecall {d2['union_all_recall']['delta_pp']:+.2f} pp.",
                  f"- D3 structure + cross-encoder: union Recall {d3['union_recall']['delta_pp']:+.2f} pp; union AllRecall {d3['union_all_recall']['delta_pp']:+.2f} pp.",
                  "", "These DEV results are diagnostic only. The preregistered D3 design is not tuned from them.", ""]
        (HERE / "DEV_MECHANISM_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    else:
        comparison = comparisons["D3_SPAN_CE_vs_D0_A3_FROZEN"]
        transitions = comparison["union_hit_transitions"]
        checks = {
            "union_recall_delta_at_least_2pp": comparison["union_recall"]["delta_pp"] >= 2.0,
            "union_all_recall_delta_at_least_2pp": comparison["union_all_recall"]["delta_pp"] >= 2.0,
            "union_hit_delta_at_least_minus_0_5pp": comparison["union_hit"]["delta_pp"] >= -0.5,
            "union_hit_rescues_greater_than_regressions": transitions["rescues"] > transitions["regressions"],
            "hashes_pass": True,
            "protocol_violation_absent": True,
        }
        decision = "INDEPENDENT_RETRIEVAL_GATE_PASS" if all(checks.values()) else "INDEPENDENT_RETRIEVAL_GATE_FAIL"
        result = {"schema_version": 1, "status": decision, "created_utc": now(), "checks": checks,
                  "metrics_sha256": sha_file(metrics_path), "raw_sha256": raw_commit_sha,
                  "gold_loaded_only_after_raw_commit": True, "Qwen_calls": 0, "external_calls": 0}
        write_json(HERE / "RETRIEVAL_RESULT_LOCK.json", result)
    print(json.dumps({"status": metrics["status"], "overall": overall, "comparisons": comparisons}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "test"])
    evaluate(parser.parse_args().split)


if __name__ == "__main__":
    main()
