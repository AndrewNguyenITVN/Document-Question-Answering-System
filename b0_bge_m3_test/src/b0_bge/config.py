from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
B1_ROOT = WORKSPACE_ROOT / "b1_m3docrag_test"
DATASET_ROOT = B1_ROOT / "data" / "MMLongBench-Doc"
B1_REGISTRY = B1_ROOT / "audit" / "smoke50_page_corrections.json"
B1_RETRIEVAL = B1_ROOT / "outputs" / "smoke50_retrieval.jsonl"
B1_AUDITED_METRICS = B1_ROOT / "outputs" / "smoke50_audited_openai_metrics.json"
CACHE_ROOT = PROJECT_ROOT / "cache"
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"

MODEL_NAME = "BAAI/bge-m3"
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 64
PAGE_AGGREGATION = "max"
NORMALIZED = True
SIMILARITY = "dot_product_of_l2_normalized_dense_vectors"

