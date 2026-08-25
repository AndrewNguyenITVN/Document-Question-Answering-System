from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
CONFIG_PATH = ROOT / "preregistered_config.json"
V11 = WORKSPACE / "validation_retrieval_v11_test"
POPULATION_ROOT = WORKSPACE / "validation_population_test"
POPULATION = POPULATION_ROOT / "outputs" / "validation150_population.json"
REGISTRY = POPULATION_ROOT / "audit" / "validation150_page_corrections.json"
BGE_RANKINGS = V11 / "outputs" / "b0_bge_full_rankings.jsonl"
COLPALI_RANKINGS = V11 / "outputs" / "b1_colpali_full_rankings.jsonl"
RRF_RANKINGS = V11 / "outputs" / "b2_equal_rrf_full_rankings.jsonl"
V11_MANIFEST = V11 / "outputs" / "v11_v12_manifest.json"
TEXT_DIAGNOSTIC = V11 / "outputs" / "v12_text_availability_diagnostic.json"
B0_QUERY_TELEMETRY = V11 / "outputs" / "b0_query_telemetry.json"
B1_QUERY_TELEMETRY = V11 / "outputs" / "b1_query_telemetry.json"


def config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
