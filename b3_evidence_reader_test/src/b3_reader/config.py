from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
B1_ROOT = WORKSPACE_ROOT / "b1_m3docrag_test"
B0_ROOT = WORKSPACE_ROOT / "b0_bge_m3_test"
B2_ROOT = WORKSPACE_ROOT / "b2_page_rrf_test"
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"
PROMPTS_ROOT = PROJECT_ROOT / "prompts"

FROZEN_ORACLE = B1_ROOT / "outputs" / "oracle_reader_predictions.jsonl"
FROZEN_ORACLE_OPENAI = B1_ROOT / "outputs" / "oracle_reader_openai_extracted.jsonl"
FROZEN_ORACLE_METRICS = B1_ROOT / "outputs" / "oracle_reader_openai_metrics.json"
CORRECTION_REGISTRY = B1_ROOT / "audit" / "smoke50_page_corrections.json"
OFFICIAL_EXTRACTION_PROMPT = B1_ROOT / "eval" / "prompt_for_answer_extraction.md"

READER_MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"
READER_BITS = 4
VISUAL_TOKENS_PER_PAGE = 512
MAX_PIXELS = VISUAL_TOKENS_PER_PAGE * 28 * 28
DIRECT_CONTROL_MAX_NEW_TOKENS = 64
EVIDENCE_EXTRACTION_MAX_NEW_TOKENS = 128
SYNTHESIS_MAX_NEW_TOKENS = 64
DO_SAMPLE = False
OPENAI_EVALUATOR_MODEL = "gpt-4o-2024-08-06"

EXTRACTION_PROMPT = PROMPTS_ROOT / "evidence_extraction.txt"
SYNTHESIS_PROMPT = PROMPTS_ROOT / "answer_synthesis.txt"

