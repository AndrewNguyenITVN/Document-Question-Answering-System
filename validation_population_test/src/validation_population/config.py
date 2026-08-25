from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
B1_ROOT = WORKSPACE_ROOT / "b1_m3docrag_test"
DATASET_ROOT = B1_ROOT / "data" / "MMLongBench-Doc"
SAMPLES_PATH = DATASET_ROOT / "samples.json"
PDF_ROOT = DATASET_ROOT / "documents"
HF_METADATA = DATASET_ROOT / ".cache" / "huggingface" / "download" / "README.md.metadata"
PILOT_POPULATION = B1_ROOT / "outputs" / "oracle_reader_predictions.jsonl"

OUTPUTS_ROOT = PROJECT_ROOT / "outputs"
AUDIT_ROOT = PROJECT_ROOT / "audit"
VIEWS_ROOT = AUDIT_ROOT / "views"

SEED = 20260825
TARGET_SAMPLES = 150
TARGET_DOCUMENTS = 30
QA_PER_DOCUMENT_CAP = 10
RESERVE_SAMPLES = 30

PILOT_DOCS = {
    "e79deb02a0c0e87511080836c5d4347b.pdf",
    "afe620b9beac86c1027b96d31d396407.pdf",
    "BESTBUY_2023_10K.pdf",
}

COVERAGE_GOALS = {
    "cross_page": 30,
    "table": 30,
    "chart_figure": 15,
    "text_layout": 30,
}

