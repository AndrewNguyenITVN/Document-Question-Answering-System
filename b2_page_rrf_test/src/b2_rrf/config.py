from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
B0_ROOT = WORKSPACE_ROOT / "b0_bge_m3_test"
B1_ROOT = WORKSPACE_ROOT / "b1_m3docrag_test"
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"

B0_RETRIEVAL = B0_ROOT / "outputs" / "b0_bge_retrieval.jsonl"
B0_METRICS = B0_ROOT / "outputs" / "b0_bge_metrics.json"
B0_COMPARISON = B0_ROOT / "outputs" / "b0_vs_b1_retrieval.json"
B0_COMPLEMENTARITY = B0_ROOT / "outputs" / "b0_b1_complementarity.json"
B1_RETRIEVAL = B1_ROOT / "outputs" / "smoke50_retrieval.jsonl"
B1_METRICS = B1_ROOT / "outputs" / "smoke50_audited_openai_metrics.json"
CORRECTION_REGISTRY = B1_ROOT / "audit" / "smoke50_page_corrections.json"

BGE_FULL_RANKINGS = OUTPUTS_ROOT / "b2_bge_full_rankings.jsonl"
COLPALI_FULL_RANKINGS = OUTPUTS_ROOT / "b2_colpali_full_rankings.jsonl"
RRF_K = 60
WEIGHT_BGE = 1.0
WEIGHT_COLPALI = 1.0
TIE_BREAK = "descending_rrf_score_then_ascending_best_individual_rank_then_ascending_page_idx"

