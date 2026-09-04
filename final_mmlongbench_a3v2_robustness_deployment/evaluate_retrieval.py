from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
RAW = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
RAW_LOCK = HERE / "A3_V2_FULL1091_RETRIEVAL_LOCK.json"
GOLD = ROOT / "hybrid_v2_text_p0" / "outputs" / "hybrid_v2_text_p0_audited_population.json"
OUTPUT = HERE / "FULL1091_RETRIEVAL_METRICS.json"
EXPECTED_GOLD_SHA = "72740fce0ee9355d91f5d4227b899b84f6b1ebeb03a8dbbfa756c777a7105b3b"


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def metric(golds: list[set[int]], predictions: list[set[int]]) -> dict[str, Any]:
    if not golds or len(golds) != len(predictions):
        raise RuntimeError("Metric population mismatch")
    hits = [bool(gold & predicted) for gold, predicted in zip(golds, predictions)]
    recalls = [len(gold & predicted) / len(gold) for gold, predicted in zip(golds, predictions)]
    all_hits = [gold <= predicted for gold, predicted in zip(golds, predictions)]
    return {
        "n": len(golds),
        "EvidenceHit": sum(hits) / len(hits),
        "EvidenceRecall": sum(recalls) / len(recalls),
        "AllEvidenceRecall": sum(all_hits) / len(all_hits),
        "hit_count": sum(hits),
        "all_evidence_count": sum(all_hits),
    }


def transition(golds: list[set[int]], old: list[set[int]], new: list[set[int]]) -> dict[str, int]:
    old_hit = [bool(gold & predicted) for gold, predicted in zip(golds, old)]
    new_hit = [bool(gold & predicted) for gold, predicted in zip(golds, new)]
    rescues = sum(not before and after for before, after in zip(old_hit, new_hit))
    regressions = sum(before and not after for before, after in zip(old_hit, new_hit))
    return {"rescues": rescues, "regressions": regressions, "net": rescues - regressions}


def delta(new: dict[str, Any], old: dict[str, Any]) -> dict[str, float]:
    return {
        key + "_pp": 100 * (float(new[key]) - float(old[key]))
        for key in ("EvidenceHit", "EvidenceRecall", "AllEvidenceRecall")
    }


def main() -> None:
    lock = read_json(RAW_LOCK)
    if lock["status"] != "A3_V2_FULL1091_RETRIEVAL_RAW_LOCKED_NO_GOLD":
        raise RuntimeError("Raw retrieval lock is not valid")
    if sha_file(RAW) != lock["raw_sha256"]:
        raise RuntimeError("Raw retrieval drift")
    relative = RAW_LOCK.relative_to(ROOT).as_posix()
    commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True).strip()
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    if committed != RAW_LOCK.read_bytes():
        raise RuntimeError("Raw retrieval lock was not committed before gold access")
    if sha_file(GOLD) != EXPECTED_GOLD_SHA:
        raise RuntimeError("Historical audited evidence population drift")

    rows = {row["sample_id"]: row for row in read_jsonl(RAW)}
    gold_artifact = read_json(GOLD)
    audited = gold_artifact["audited_rows"]
    if len(audited) != 838 or len(gold_artifact["excluded_rows"]) != 9:
        raise RuntimeError("Historical evidence population count drift")

    golds = []
    c3 = []
    a3 = []
    a3v2 = []
    documents = []
    for item in audited:
        row = rows[item["sample_id"]]
        if row["source_index"] != item["source_index"] or row["question_sha256"] != item["question_hash"]:
            raise RuntimeError("Gold/raw identity mismatch")
        golds.append(set(int(page) for page in item["gold_pages_display_1_based"]))
        c3.append(set(int(page) for page in row["c3_display_pages_1_based"]))
        a3.append(set(int(span["display_page"]) for span in row["arms"]["A3_FROZEN"]["accepted"]))
        a3v2.append(set(int(span["display_page"]) for span in row["arms"]["A3_V2"]["accepted"]))
        documents.append(row["doc_id"])

    metrics = {
        "C3": metric(golds, c3),
        "A3_text": metric(golds, a3),
        "A3_union_C3": metric(golds, [left | right for left, right in zip(c3, a3)]),
        "A3_V2_text": metric(golds, a3v2),
        "A3_V2_union_C3": metric(golds, [left | right for left, right in zip(c3, a3v2)]),
    }
    payload = {
        "schema_version": 1,
        "status": "POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_RETRIEVAL_COMPLETE",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "RETROSPECTIVE_ROBUSTNESS_ANALYSIS_ON_REUSED_POPULATION",
        "full_population": {"qa": 1091, "documents": 135, "answerable": 847, "unanswerable": 244},
        "retrieval_evaluable_population": {
            "qa": 838,
            "documents": len(set(documents)),
            "excluded_invalid_or_empty_evidence_labels": 9,
            "historical_audited_population_sha256": EXPECTED_GOLD_SHA,
        },
        "metrics": metrics,
        "A3_V2_vs_A3": {
            "text_delta": delta(metrics["A3_V2_text"], metrics["A3_text"]),
            "union_delta": delta(metrics["A3_V2_union_C3"], metrics["A3_union_C3"]),
            "text_hit_transitions": transition(golds, a3, a3v2),
            "union_hit_transitions": transition(
                golds,
                [left | right for left, right in zip(c3, a3)],
                [left | right for left, right in zip(c3, a3v2)],
            ),
        },
        "raw_retrieval_lock_commit": commit,
        "raw_retrieval_sha256": lock["raw_sha256"],
        "gold_loaded_only_after_raw_commit": True,
        "new_quality_gate_defined": False,
        "Qwen_calls": 0,
        "external_calls": 0,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
