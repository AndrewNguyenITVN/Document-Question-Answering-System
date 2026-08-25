from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
B1_ROOT = WORKSPACE_ROOT / "b1_m3docrag_test"
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"

FROZEN_RETRIEVAL = B1_ROOT / "outputs" / "smoke50_retrieval.jsonl"
FROZEN_READER32_RAW = B1_ROOT / "outputs" / "smoke50_predictions.jsonl"
FROZEN_READER32_OPENAI = B1_ROOT / "outputs" / "smoke50_openai_extracted.jsonl"
FROZEN_ELIGIBLE_POPULATION = B1_ROOT / "outputs" / "oracle_reader_predictions.jsonl"
OFFICIAL_EXTRACTION_PROMPT = B1_ROOT / "eval" / "prompt_for_answer_extraction.md"

ELIGIBLE_RETRIEVAL = OUTPUTS_ROOT / "top3_frozen_retrieval_37.jsonl"
READER32_OPENAI = OUTPUTS_ROOT / "reader32_openai_extracted_37.jsonl"
READER64_RAW = OUTPUTS_ROOT / "reader64_predictions.jsonl"
READER64_OPENAI = OUTPUTS_ROOT / "reader64_openai_extracted.jsonl"

READER_MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"
READER_BITS = 4
TOP_K = 3
VISUAL_TOKENS_PER_PAGE = 512
MAX_PIXELS = VISUAL_TOKENS_PER_PAGE * 28 * 28
READER32_MAX_NEW_TOKENS = 32
READER64_MAX_NEW_TOKENS = 64
OPENAI_MODEL = "gpt-4o-2024-08-06"
PROMPT_SHA256 = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"

