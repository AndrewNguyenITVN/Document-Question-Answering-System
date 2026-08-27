from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
DATASET_ROOT = WORKSPACE / "b1_m3docrag_test" / "data" / "MMLongBench-Doc"
SAMPLES = DATASET_ROOT / "samples.json"
PDFS = DATASET_ROOT / "documents"
OUTPUTS = ROOT / "outputs"
AUDIT = ROOT / "audit"
VIEWS = AUDIT / "views"
PROTOCOL = ROOT / "FINAL_PROTOCOL_FREEZE.json"
SELECTION_CONFIG = ROOT / "preregistered_population_config.json"
EXPOSURE_REGISTRY = AUDIT / "exposed_document_registry.json"

PRIOR_ROOTS = [
    "b1_m3docrag_test", "b0_bge_m3_test", "b2_page_rrf_test",
    "b3_evidence_reader_test", "b3_1_top3_reader_budget_test",
    "validation_population_test", "validation_retrieval_v11_test",
    "v20_protected_fixed_test", "v21_adaptive_protected_test",
    "v22_reader64_confirmation_test",
]

EXPECTED_QA_SHA256 = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
EXPECTED_PDF_AGGREGATE_SHA256 = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
EXPECTED_QA_COUNT = 1091
EXPECTED_PDF_COUNT = 135
