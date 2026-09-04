from __future__ import annotations

import hashlib
import json
import math
import random
import re
import statistics
import string
import subprocess
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT / "hybrid_p1a_sciegqa" / "source" / "downloads" / "SciEGQA_Bench.jsonl"
ARMS = ["A0", "A3", "A3_V2"]
SEED = 20260904
DRAWS = 10_000


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def committed(path: Path) -> None:
    relative = path.relative_to(ROOT).as_posix()
    subprocess.check_output(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, stderr=subprocess.STDOUT)
    require(subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", relative], cwd=ROOT,
                           stdout=subprocess.PIPE).returncode == 0, f"Committed raw drift: {relative}")


def normalize(value: str) -> list[str]:
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    value = "".join(" " if unicodedata.category(char).startswith("P") or char in string.punctuation else char for char in value)
    return [token for token in value.split() if token not in {"a", "an", "the"}]


def score(prediction: str, references: list[str]) -> tuple[float, float]:
    pred = normalize(prediction)
    best_f1 = best_em = 0.0
    for reference in references:
        gold = normalize(reference)
        overlap = sum((Counter(pred) & Counter(gold)).values())
        f1 = 1.0 if not pred and not gold else (0.0 if not pred or not gold or overlap == 0 else 2 * overlap / (len(pred) + len(gold)))
        em = float(pred == gold)
        best_f1, best_em = max(best_f1, f1), max(best_em, em)
    return best_f1, best_em


def percentile(values: list[float], p: float) -> float:
    values = sorted(values); position = (len(values) - 1) * p; low = math.floor(position); high = math.ceil(position)
    return values[low] if low == high else values[low] * (high - position) + values[high] * (position - low)


def bootstrap(rows: list[dict], field: str, left: str, right: str, cluster: bool) -> list[float]:
    rng = random.Random(SEED + int(hashlib.sha256(f"{field}|{left}|{right}|{cluster}".encode()).hexdigest()[:8], 16))
    draws = []
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for row in rows: by_doc[row["doc_id"]].append(row)
    docs = sorted(by_doc)
    for _ in range(DRAWS):
        sampled = ([item for _doc in [rng.choice(docs) for _ in docs] for item in by_doc[_doc]] if cluster
                   else [rng.choice(rows) for _ in rows])
        draws.append(statistics.fmean(item[right][field] - item[left][field] for item in sampled) * 100)
    return [percentile(draws, .025), percentile(draws, .975)]


def mcnemar(rescues: int, regressions: int) -> float:
    n = rescues + regressions
    if n == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(rescues, regressions) + 1)) / 2**n)


def main() -> None:
    require(read_json(HERE / "RETRIEVAL_RESULT_LOCK.json")["status"] == "INDEPENDENT_RETRIEVAL_GATE_PASS", "Gate failure")
    manifest = read_json(HERE / "test_manifest.json")
    source = read_jsonl(SOURCE)
    raw: dict[str, list[dict]] = {}
    for arm in ARMS:
        path = HERE / f"qa_{arm.lower()}_raw.jsonl"; lock_path = HERE / f"QA_{arm}_RAW_LOCK.json"
        committed(path); committed(lock_path)
        raw[arm] = read_jsonl(path); lock = read_json(lock_path)
        require(len(raw[arm]) == 320 and sha_file(path) == lock["raw_sha256"] and lock["gold_loaded"] is False, f"Raw lock failure {arm}")
    rows = []
    for index, sample in enumerate(manifest["samples"]):
        gold = source[sample["source_index"]]
        require(gold["query"] == sample["question"] and gold["doc_name"] == sample["doc_id"], "Gold alignment failure")
        answer = gold["answer"]
        references = [str(x) for x in answer] if isinstance(answer, list) else [str(answer)]
        item: dict[str, Any] = {"sample_id": sample["sample_id"], "doc_id": sample["doc_id"], "category": sample["category"]}
        for arm in ARMS:
            candidate = raw[arm][index]
            require(candidate["sample_id"] == sample["sample_id"], "Raw alignment failure")
            f1, em = score(candidate["raw_qwen_output"], references)
            item[arm] = {"f1": f1, "em": em}
        rows.append(item)
    overall = {arm: {"f1": statistics.fmean(row[arm]["f1"] for row in rows) * 100,
                     "em": statistics.fmean(row[arm]["em"] for row in rows) * 100,
                     "mean_generation_ms": statistics.fmean(x["latency_ms"] for x in raw[arm]),
                     "p95_generation_ms": sorted(x["latency_ms"] for x in raw[arm])[math.ceil(.95*320)-1],
                     "peak_cuda_allocated_mb": max(x["peak_cuda_allocated_mb"] for x in raw[arm]),
                     "token_ceiling_hits": sum(x["token_ceiling_hit"] for x in raw[arm])} for arm in ARMS}
    comparisons = {}
    for left in ("A0", "A3"):
        key = f"A3_V2_vs_{left}"; comparisons[key] = {}
        for field in ("f1", "em"):
            delta = overall["A3_V2"][field] - overall[left][field]
            comparisons[key][field] = {"delta_pp": delta,
                "paired_bootstrap_95ci_pp": bootstrap(rows, field, left, "A3_V2", False),
                "document_cluster_bootstrap_95ci_pp": bootstrap(rows, field, left, "A3_V2", True)}
        rescues = sum(row[left]["em"] == 0 and row["A3_V2"]["em"] == 1 for row in rows)
        regressions = sum(row[left]["em"] == 1 and row["A3_V2"]["em"] == 0 for row in rows)
        comparisons[key]["em_transitions"] = {"rescues": rescues, "regressions": regressions,
                                               "net": rescues-regressions, "mcnemar_exact_p": mcnemar(rescues, regressions)}
        comparisons[key]["f1_improved_equal_regressed"] = {
            "improved": sum(row["A3_V2"]["f1"] > row[left]["f1"] for row in rows),
            "equal": sum(row["A3_V2"]["f1"] == row[left]["f1"] for row in rows),
            "regressed": sum(row["A3_V2"]["f1"] < row[left]["f1"] for row in rows)}
    primary = comparisons["A3_V2_vs_A3"]
    serious_em_regression = primary["em"]["delta_pp"] <= -2.0 and primary["em_transitions"]["regressions"] > primary["em_transitions"]["rescues"]
    confirmed = (primary["f1"]["delta_pp"] >= 1.5 and primary["f1"]["paired_bootstrap_95ci_pp"][0] > 0 and
                 primary["f1"]["document_cluster_bootstrap_95ci_pp"][0] > 0 and not serious_em_regression)
    label = "INDEPENDENT_A3_V2_CONFIRMED" if confirmed else ("INDEPENDENT_A3_V2_DIRECTIONAL" if primary["f1"]["delta_pp"] > 0 else "INDEPENDENT_A3_V2_FAIL")
    categories = {category: {arm: {field: statistics.fmean(row[arm][field] for row in subset) * 100 for field in ("f1", "em")} for arm in ARMS}
                  for category in sorted({row["category"] for row in rows}) for subset in [[r for r in rows if r["category"] == category]]}
    result = {"schema_version": 1, "status": label, "created_utc": datetime.now(timezone.utc).isoformat(),
              "primary_comparison": "A3_V2_vs_A3", "qa": 320, "documents": 64, "overall": overall,
              "comparisons": comparisons, "categories": categories, "serious_em_regression": serious_em_regression,
              "bootstrap_draws": DRAWS, "seed": SEED, "metric_note": "Local normalized token F1/EM; not official SciEGQA LLM accuracy.",
              "raw_committed_before_gold": True, "Qwen_calls": 960, "external_calls": 0, "QUALITY_RESEARCH": "STOP",
              "DEPLOYMENT": "DEPLOYMENT_NOT_EVALUATED"}
    write_json(HERE / "QA_METRICS.json", result)
    lock = {"status": label, "metrics_sha256": sha_file(HERE / "QA_METRICS.json"), "QUALITY_RESEARCH": "STOP",
            "external_calls": 0, "official_sciegqa_evaluator_used": False, "created_utc": datetime.now(timezone.utc).isoformat()}
    write_json(HERE / "FINAL_RESULT_LOCK.json", lock)
    report = ["# A3-V2 Independent Confirmation — Final Report", "", f"STATUS = {label}", "", "| Arm | Local token F1 | Local EM | Mean generation | Peak CUDA allocated |", "|---|---:|---:|---:|---:|"]
    for arm in ARMS: report.append(f"| {arm} | {overall[arm]['f1']:.2f} | {overall[arm]['em']:.2f} | {overall[arm]['mean_generation_ms']:.0f} ms | {overall[arm]['peak_cuda_allocated_mb']:.0f} MB |")
    report += ["", "## Primary A3-V2 versus A3", "", f"- F1 delta: {primary['f1']['delta_pp']:+.2f} pp; paired CI {primary['f1']['paired_bootstrap_95ci_pp']}; document-cluster CI {primary['f1']['document_cluster_bootstrap_95ci_pp']}.",
               f"- EM delta: {primary['em']['delta_pp']:+.2f} pp; transitions {primary['em_transitions']['rescues']}/{primary['em_transitions']['regressions']} rescues/regressions.",
               "- Metrics are deterministic local token F1/EM, not the official external SciEGQA judge.", "- No external evaluator was called.", "", "QUALITY_RESEARCH = STOP", "DEPLOYMENT = DEPLOYMENT_NOT_EVALUATED", ""]
    (HERE / "FINAL_REPORT.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps({"status": label, "overall": overall, "primary": primary}, indent=2))


if __name__ == "__main__":
    main()
