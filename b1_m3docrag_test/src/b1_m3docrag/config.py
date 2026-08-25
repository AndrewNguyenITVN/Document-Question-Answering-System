from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = PROJECT_ROOT / "data" / "MMLongBench-Doc"
PAGES_ROOT = PROJECT_ROOT / "cache" / "pages"
EMBEDDINGS_ROOT = PROJECT_ROOT / "cache" / "colpali"
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"

COLPALI_BACKBONE = "vidore/colpaligemma-3b-pt-448-base"
COLPALI_ADAPTER = "vidore/colpali-v1.2"
READER_MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"

