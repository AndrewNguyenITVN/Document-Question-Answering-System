from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
F10 = WORKSPACE / "final_heldout_population_f10"
DATASET = WORKSPACE / "b1_m3docrag_test" / "data" / "MMLongBench-Doc"
PDFS = DATASET / "documents"
SAMPLES = DATASET / "samples.json"
OUTPUTS = ROOT / "outputs"
CACHE = ROOT / "cache"
INPUTS = ROOT / "inputs"

PROTOCOL = F10 / "FINAL_PROTOCOL_FREEZE.json"
POPULATION = F10 / "outputs" / "final_heldout_population.json"
CORRECTIONS = F10 / "audit" / "final_heldout_page_corrections.json"
EXPOSURE = F10 / "audit" / "exposed_document_registry.json"
F10_MANIFEST = F10 / "outputs" / "final_heldout_manifest.json"
BLIND_POPULATION = INPUTS / "f11_blind_population.json"
PREREGISTERED = ROOT / "F11_PREREGISTERED_CONFIG.json"

EXPECTED = {
    "protocol_sha256": "00615e4409ab664ab95ea6204bf80c2c37d1fa4affcf91f13b7ce9107fee5b6e",
    "population_sha256": "d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099",
    "correction_sha256": "ad922db73d064171c96dab20694f4fac65a84ab41d3e8a12db09e2c16dd22dd6",
    "exposure_canonical_sha256": "dc43a0fbb7fc53c3a46966eb22e49368c26347f6151ab921e7e2dbbd49dfe807",
    "manifest_canonical_sha256": "20edd20f3aa10162eca0ca206ec02ad960510e4a43973a0c35278c5130016ca1",
    "qa_sha256": "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876",
    "pdf_aggregate_sha256": "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34",
    "qa_count": 1091,
    "pdf_count": 135,
    "population_count": 150,
    "document_count": 30,
}

BGE = {
    "model": "BAAI/bge-m3",
    "revision": "5617a9f61b028005a4858fdac845db406aefb181",
    "dimension": 1024,
    "chunk_size": 512,
    "chunk_overlap": 64,
    "cross_page_chunks": False,
    "normalized": True,
    "similarity": "dot_product_of_l2_normalized_dense_vectors",
    "query_instruction": None,
    "page_aggregation": "max_chunk_score",
    "batch_size": 2,
}

COLPALI = {
    "backbone": "vidore/colpaligemma-3b-pt-448-base",
    "backbone_revision": "30ab955d073de4a91dc5a288e8c97226647e3e5a",
    "adapter": "vidore/colpali-v1.2",
    "adapter_revision": "6e6cf48566f6fbb8eb429a4bf90f39006d703317",
    "dpi": 144,
    "batch_size": 1,
    "scoring": "score_multi_vector_late_interaction_maxsim",
    "tie_break": "score_desc_then_page_idx_asc",
}

RRF = {"k": 60, "bge_weight": 1.0, "colpali_weight": 1.0,
       "rank_base": 1, "tie_break": "rrf_desc_then_best_individual_rank_asc_then_page_idx_asc"}
P1 = {"protected_colpali_pages": 3, "unique_bge_pages": 2, "selected_budget": 5,
      "fallback": "remaining_unused_colpali_in_original_order", "score_fusion": False}
S3 = {"text_available_false": "C5", "text_available_true": "P1", "selected_budget": 5,
      "additional_features": []}

RAW_ARTIFACTS = [
    "f11_text_availability.json",
    "f11_bge_full_rankings.jsonl",
    "f11_colpali_full_rankings.jsonl",
    "f11_c3_pages.jsonl",
    "f11_c5_pages.jsonl",
    "f11_equal_rrf_full_rankings.jsonl",
    "f11_p1_full_rankings.jsonl",
    "f11_p1_pages.jsonl",
    "f11_s3_full_rankings.jsonl",
    "f11_s3_pages.jsonl",
]
