from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
CONFIG_PATH = ROOT / "preregistered_config.json"
POP_ROOT = WORKSPACE / "validation_population_test"
V11_ROOT = WORKSPACE / "validation_retrieval_v11_test"
V20_ROOT = WORKSPACE / "v20_protected_fixed_test"
POPULATION = POP_ROOT / "outputs" / "validation150_population.json"
REGISTRY = POP_ROOT / "audit" / "validation150_page_corrections.json"
BGE_RANKINGS = V11_ROOT / "outputs" / "b0_bge_full_rankings.jsonl"
COLPALI_RANKINGS = V11_ROOT / "outputs" / "b1_colpali_full_rankings.jsonl"
TEXT_DIAGNOSTIC = V11_ROOT / "outputs" / "v12_text_availability_diagnostic.json"
B0_TELEMETRY = V11_ROOT / "outputs" / "b0_query_telemetry.json"
B1_TELEMETRY = V11_ROOT / "outputs" / "b1_query_telemetry.json"
V20_RANKINGS = V20_ROOT / "outputs" / "v20_protected_full_rankings.jsonl"

CORE_FEATURES = ["text_available", "document_page_count", "overlap_c3_b3", "overlap_c3_b5",
                 "overlap_c5_b5", "bge_unique_top5_count"]
SCORE_FEATURES = ["colpali_gap_1_2_rel", "colpali_gap_3_4_rel", "colpali_top5_spread_rel",
                  "bge_gap_1_2_rel", "bge_gap_3_4_rel", "bge_top5_spread_rel"]
BGE_DEPENDENT_FEATURES = {"overlap_c3_b3", "overlap_c3_b5", "overlap_c5_b5",
                          "bge_unique_top5_count", "bge_gap_1_2_rel", "bge_gap_3_4_rel",
                          "bge_top5_spread_rel"}
ACTIONS = ["STOP", "VISUAL_EXPAND", "TEXT_EXPAND"]


def config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
