from __future__ import annotations

import math

from .config import ACTIONS, CORE_FEATURES, SCORE_FEATURES


def pages(row: dict) -> list[int]:
    return [int(item["page_idx"]) for item in row["ranking"]]


def validate_ranking(row: dict) -> None:
    order = pages(row)
    page_count = int(row["page_count"])
    if len(order) != page_count or sorted(order) != list(range(page_count)) or len(set(order)) != page_count:
        raise ValueError(f"Invalid full ranking: {row['sample_id']}")
    if [int(item["rank"]) for item in row["ranking"]] != list(range(1, page_count + 1)):
        raise ValueError(f"Invalid rank convention: {row['sample_id']}")


def action_pages(colpali_pages: list[int], bge_pages: list[int], action: str, budget: int = 5) -> list[int]:
    if action not in ACTIONS:
        raise ValueError(action)
    protected = list(colpali_pages[:3])
    if action == "STOP":
        return protected
    if action == "VISUAL_EXPAND":
        return list(colpali_pages[:budget])
    selected = list(protected)
    for page in bge_pages:
        if len(selected) >= min(budget, len(colpali_pages)):
            break
        if page not in selected:
            selected.append(page)
    for page in colpali_pages:
        if len(selected) >= min(budget, len(colpali_pages)):
            break
        if page not in selected:
            selected.append(page)
    return selected


def all_actions(colpali_pages: list[int], bge_pages: list[int]) -> dict[str, list[int]]:
    return {action: action_pages(colpali_pages, bge_pages, action) for action in ACTIONS}


def _relative_features(values: list[float], epsilon: float) -> tuple[float, float, float]:
    if len(values) < 5 or not all(math.isfinite(value) for value in values[:5]):
        raise ValueError("Five finite scores are required")
    denominator = max(abs(values[0]), epsilon)
    return ((values[0] - values[1]) / denominator,
            (values[2] - values[3]) / denominator,
            (max(values[:5]) - min(values[:5])) / denominator)


def feature_availability(colpali: list[dict], bge: list[dict]) -> dict:
    col_ok = all(len(row["ranking"]) >= 5 and all("score" in item and isinstance(item["score"], (int, float))
                 and math.isfinite(float(item["score"])) for item in row["ranking"][:5]) for row in colpali)
    bge_ok = all(len(row["ranking"]) >= 5 and all("page_score" in item and isinstance(item["page_score"], (int, float))
                 and math.isfinite(float(item["page_score"])) for item in row["ranking"][:5]) for row in bge)
    return {"score_features_available": bool(col_ok and bge_ok),
            "colpali_score_field": "score" if col_ok else None,
            "bge_score_field": "page_score" if bge_ok else None,
            "rows_audited": len(colpali), "pages_per_row_audited": 5,
            "decision": "use_full_12_feature_set" if col_ok and bge_ok else "use_core_6_feature_set",
            "gold_evidence_read_for_decision": False}


def extract_features(col_row: dict, bge_row: dict, text_available: bool, epsilon: float,
                     scores_available: bool = True) -> dict:
    c, b = pages(col_row), pages(bge_row)
    result = {
        "text_available": bool(text_available),
        "document_page_count": int(col_row["page_count"]),
        "overlap_c3_b3": len(set(c[:3]) & set(b[:3])),
        "overlap_c3_b5": len(set(c[:3]) & set(b[:5])),
        "overlap_c5_b5": len(set(c[:5]) & set(b[:5])),
        "bge_unique_top5_count": len(set(b[:5]) - set(c[:3])),
    }
    if scores_available:
        c_values = [float(item["score"]) for item in col_row["ranking"][:5]]
        c12, c34, spread = _relative_features(c_values, epsilon)
        result.update({"colpali_gap_1_2_rel": c12, "colpali_gap_3_4_rel": c34,
                       "colpali_top5_spread_rel": spread})
        if text_available:
            b_values = [float(item["page_score"]) for item in bge_row["ranking"][:5]]
            b12, b34, bspread = _relative_features(b_values, epsilon)
        else:
            b12 = b34 = bspread = 0.0
        result.update({"bge_gap_1_2_rel": b12, "bge_gap_3_4_rel": b34,
                       "bge_top5_spread_rel": bspread})
    expected = CORE_FEATURES + (SCORE_FEATURES if scores_available else [])
    if list(result) != expected:
        raise AssertionError("Feature order drift")
    return result
