from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parent
OUTPUTS = PROJECT / "outputs"
PREREG = PROJECT / "R5_1_PREREGISTERED_CONFIG.json"
R1 = WORKSPACE / "qwen3_reader_upgrade"
R1_RAW = R1 / "outputs" / "qwen3_c3_raw_predictions.jsonl"
R1_EVALUATED = R1 / "outputs" / "qwen3_extracted_predictions.jsonl"
R1_RESOURCES = R1 / "outputs" / "qwen3_resource_telemetry.json"
POPULATION = WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
R3C = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade"
ROI_SELECTED = R3C / "outputs" / "r3c_arm_a_selected_roi.jsonl"
ROI_REGIONS = R3C / "outputs" / "r3c_arm_a_region_manifest.jsonl"
ROI_CACHE_LOCK = R3C / "outputs" / "r3c_arm_a_region_cache_manifest.json"
ROI_POLICY_CODE = R3C / "src" / "r3c" / "roi.py"
R50R_LOCK = WORKSPACE / "qwen3_r5_0r_single_roi_technical" / "outputs" / "R5_0R_TECHNICAL_RESULTS_LOCK.json"
RAW = OUTPUTS / "r5_1_single_roi_raw_predictions.jsonl"
RAW_LOCK = OUTPUTS / "R5_1_SINGLE_ROI_RAW_LOCK.json"
EVALUATOR_RECORDS = OUTPUTS / "r5_1_evaluator_records.jsonl"
EVALUATED = OUTPUTS / "r5_1_evaluated_predictions.jsonl"
EVALUATED_LOCK = OUTPUTS / "R5_1_EVALUATED_LOCK.json"
EXTRACTION_PROMPT = WORKSPACE / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
ANSWER_EVAL = WORKSPACE / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
ENV_PATH = WORKSPACE / "b1_m3docrag_test" / ".env"
CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
