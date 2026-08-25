from __future__ import annotations

import json
from pathlib import Path

from .io_utils import read_jsonl, write_json
from .metrics import in_category, metrics_with_categories, retrieval_metrics


METRIC_KEYS = (
    "hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5",
    "all_evidence_recall@1", "all_evidence_recall@3", "all_evidence_recall@5", "mrr",
)


def is_hit(row: dict, k: int = 3) -> bool:
    return bool(set(row["audited_gold_pages"]) & set(row["retrieved_pages"][:k]))


def is_all_evidence(row: dict, k: int = 3) -> bool:
    return set(row["audited_gold_pages"]) <= set(row["retrieved_pages"][:k])


def baseline_rows(full_rows: list[dict]) -> list[dict]:
    return [{**row, "retrieved_pages": [item["page_idx"] for item in row["ranking"]]} for row in full_rows]


def assert_metrics_equal(actual: dict, expected: dict, label: str) -> None:
    for key in METRIC_KEYS:
        if abs(float(actual[key]) - float(expected[key])) > 1e-12:
            raise ValueError(f"{label} regenerated {key} differs from frozen artifact")


def union_diagnostic(bge_rows: list[dict], colpali_rows: list[dict]) -> dict:
    results = {"status": "diagnostic_union_upper_bound_not_a_retriever", "population": len(bge_rows), "metrics": {}}
    for k in (1, 3, 5):
        hit, all_evidence = [], []
        for bge, colpali in zip(bge_rows, colpali_rows):
            gold = set(bge["audited_gold_pages"])
            bge_set = set(bge["retrieved_pages"][:k])
            colpali_set = set(colpali["retrieved_pages"][:k])
            hit.append(float(bool(gold & bge_set) or bool(gold & colpali_set)))
            all_evidence.append(float(gold <= (bge_set | colpali_set)))
        results["metrics"][f"union_hit@{k}"] = sum(hit) / len(hit)
        results["metrics"][f"union_all_evidence@{k}"] = sum(all_evidence) / len(all_evidence)
    return results


def run_analysis(
    bge_full_path: Path,
    colpali_full_path: Path,
    b2_path: Path,
    b0_metrics_path: Path,
    b1_metrics_path: Path,
    b0_comparison_path: Path,
    frozen_complementarity_path: Path,
    three_way_output: Path,
    capture_output: Path,
    rescue_output: Path,
    union_output: Path,
) -> dict:
    bge_full, colpali_full, b2_rows = read_jsonl(bge_full_path), read_jsonl(colpali_full_path), read_jsonl(b2_path)
    if not ([row["sample_id"] for row in bge_full] == [row["sample_id"] for row in colpali_full] == [row["sample_id"] for row in b2_rows]):
        raise ValueError("Three-way populations are not identical and ordered")
    bge_rows, colpali_rows = baseline_rows(bge_full), baseline_rows(colpali_full)
    frozen_b0 = json.loads(b0_metrics_path.read_text(encoding="utf-8"))
    frozen_b1 = json.loads(b1_metrics_path.read_text(encoding="utf-8"))["retrieval"]
    frozen_category_comparison = json.loads(b0_comparison_path.read_text(encoding="utf-8"))
    b0_metrics, b1_metrics, b2_metrics = metrics_with_categories(bge_rows), metrics_with_categories(colpali_rows), metrics_with_categories(b2_rows)
    assert_metrics_equal(b0_metrics["overall"], frozen_b0["overall"], "B0")
    assert_metrics_equal(b1_metrics["overall"], frozen_b1, "B1")
    for category in b2_metrics["categories"]:
        assert_metrics_equal(b0_metrics["categories"][category], frozen_category_comparison["categories"][category]["b0_bge_m3"], f"B0/{category}")
        assert_metrics_equal(b1_metrics["categories"][category], frozen_category_comparison["categories"][category]["b1_colpali"], f"B1/{category}")
    comparison = {
        "status": "controlled_same_37_same_registry_same_metrics",
        "population": {"samples": len(b2_rows), "sample_ids": [row["sample_id"] for row in b2_rows]},
        "overall": {
            key: {
                "b0_bge_m3": b0_metrics["overall"][key],
                "b1_colpali": b1_metrics["overall"][key],
                "b2_rrf": b2_metrics["overall"][key],
                "delta_b2_minus_b1": b2_metrics["overall"][key] - b1_metrics["overall"][key],
                "delta_b2_minus_b0": b2_metrics["overall"][key] - b0_metrics["overall"][key],
            }
            for key in METRIC_KEYS
        },
        "categories": {},
    }
    for category in b2_metrics["categories"]:
        comparison["categories"][category] = {
            "samples": b2_metrics["categories"][category]["total_samples"],
            "b0_bge_m3": b0_metrics["categories"][category],
            "b1_colpali": b1_metrics["categories"][category],
            "b2_rrf": b2_metrics["categories"][category],
        }

    b2_by_id = {row["sample_id"]: row for row in b2_rows}
    frozen_parts = json.loads(frozen_complementarity_path.read_text(encoding="utf-8"))["hit_at_3"]
    capture = {
        "original_bge_only_count": frozen_parts["bge_only_hit"]["count"],
        "bge_only_captured_by_rrf": sum(is_hit(b2_by_id[sid]) for sid in frozen_parts["bge_only_hit"]["sample_ids"]),
        "original_colpali_only_count": frozen_parts["colpali_only_hit"]["count"],
        "colpali_only_retained_by_rrf": sum(is_hit(b2_by_id[sid]) for sid in frozen_parts["colpali_only_hit"]["sample_ids"]),
        "original_both_hit_count": frozen_parts["both_hit"]["count"],
        "both_hit_retained": sum(is_hit(b2_by_id[sid]) for sid in frozen_parts["both_hit"]["sample_ids"]),
        "original_both_miss_count": frozen_parts["both_miss"]["count"],
        "both_miss_rescued": sum(is_hit(b2_by_id[sid]) for sid in frozen_parts["both_miss"]["sample_ids"]),
    }

    rescues, regressions, all_rescues, all_regressions = [], [], [], []
    details = []
    for bge, colpali, b2 in zip(bge_rows, colpali_rows, b2_rows):
        sid = b2["sample_id"]
        b1_hit, b2_hit = is_hit(colpali), is_hit(b2)
        b1_all, b2_all = is_all_evidence(colpali), is_all_evidence(b2)
        if not b1_hit and b2_hit:
            rescues.append(sid)
        if b1_hit and not b2_hit:
            regressions.append(sid)
        if not b1_all and b2_all:
            all_rescues.append(sid)
        if b1_all and not b2_all:
            all_regressions.append(sid)
        if (b1_hit != b2_hit) or (b1_all != b2_all):
            details.append({
                "sample_id": sid,
                "question": b2["question"],
                "gold_pages": b2["audited_gold_pages"],
                "bge_top5": b2["bge_top5"],
                "colpali_top5": b2["colpali_top5"],
                "rrf_top5": b2["retrieved_pages"],
                "b1_hit_at_3": b1_hit,
                "b2_hit_at_3": b2_hit,
                "b1_all_evidence_at_3": b1_all,
                "b2_all_evidence_at_3": b2_all,
            })
    rescue_regression = {
        "hit_at_3": {"rescue_count": len(rescues), "rescue_sample_ids": rescues, "regression_count": len(regressions), "regression_sample_ids": regressions, "net_hit_gain": len(rescues) - len(regressions)},
        "all_evidence_at_3": {"rescue_count": len(all_rescues), "rescue_sample_ids": all_rescues, "regression_count": len(all_regressions), "regression_sample_ids": all_regressions, "net_all_evidence_gain": len(all_rescues) - len(all_regressions)},
        "details": details,
    }
    union = union_diagnostic(bge_rows, colpali_rows)

    hit_delta = comparison["overall"]["hit@3"]["delta_b2_minus_b1"]
    chart_delta = b2_metrics["categories"]["chart_figure"]["hit@3"] - b1_metrics["categories"]["chart_figure"]["hit@3"]
    secondary_gain = any(comparison["overall"][key]["delta_b2_minus_b1"] > 0 for key in ("recall@3", "all_evidence_recall@3", "mrr"))
    if hit_delta >= 1 / len(b2_rows) and secondary_gain and chart_delta >= 0:
        decision = "RRF_IMPROVES_OVER_COLPALI"
    elif hit_delta <= -2 / len(b2_rows) or chart_delta <= -1 / max(1, b2_metrics["categories"]["chart_figure"]["total_samples"]):
        decision = "RRF_HURTS_COLPALI"
    else:
        decision = "RRF_NO_CLEAR_GAIN"
    comparison["decision"] = decision
    comparison["decision_rule"] = "Improve requires >=1/37 Hit@3 gain, a secondary gain, and no chart regression; hurt requires >=2/37 Hit@3 loss or >=1 chart sample loss; otherwise no clear gain."
    write_json(three_way_output, comparison)
    write_json(capture_output, capture)
    write_json(rescue_output, rescue_regression)
    write_json(union_output, union)
    return {"comparison": comparison, "capture": capture, "rescue_regression": rescue_regression, "union": union}

