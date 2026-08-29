from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"

ROLLBACK = ROOT / "R3B_A_ROLLBACK_POINT.json"
PREREG = ROOT / "R3B_A_PREREGISTERED_ANALYSIS.json"
REPORT = ROOT / "QWEN3_R3B_A_AUTO_ROI_EVALUATION_REPORT.md"
PROVENANCE = OUTPUTS / "r3b_a_provenance_verification.json"
EXTRACTED = OUTPUTS / "r3b_a_extracted_predictions.jsonl"
EVALUATED_LOCK = OUTPUTS / "R3B_A_EVALUATED_LOCK.json"

POPULATION = WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
R2_ROOT = WORKSPACE / "qwen3_r2_bottleneck_analysis"
R2_LOCK = R2_ROOT / "outputs" / "QWEN3_R2_MAIN_RESULTS_LOCK.json"
R2_BASELINE = R2_ROOT / "outputs" / "qwen3_oracle_extracted.jsonl"
R2_METRICS = R2_ROOT / "outputs" / "qwen3_oracle_metrics.json"
R3A_ROOT = WORKSPACE / "qwen3_r3a_bottleneck_intervention"
R3A_PREREG = R3A_ROOT / "R3A_PREREGISTERED_CONFIG.json"
R3A_ACCEPTANCE = R3A_ROOT / "outputs" / "r3a_acceptance.json"
ARM_A_RAW = R3A_ROOT / "outputs" / "r3a_roi_raw_predictions.jsonl"
ARM_A_RAW_LOCK = R3A_ROOT / "outputs" / "R3A_ROI_RAW_LOCK.json"
SELECTED_REGIONS = R3A_ROOT / "outputs" / "r3a_roi_selected_regions.jsonl"
R3A_TELEMETRY = R3A_ROOT / "outputs" / "r3a_roi_preparation_telemetry.json"

EXTRACTION_PROMPT = WORKSPACE / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
ANSWER_EVAL = WORKSPACE / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
ENV_PATH = WORKSPACE / "b1_m3docrag_test" / ".env"

START_COMMIT = "5ccc2af1347bb8ad983d7d44de145ffc3dcfb4c5"
R1_TAG = "r1-qwen3-vl-8b-reader-upgrade-v1"
R1_TARGET = "5dca621257953594785d9cb70ad8a72a620086bf"
R2_TAG = "r2-qwen3-oracle-decomposition-v1"
R2_TARGET = "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"
R2_LOCK_SHA = "998521f4b30bcf64bf8bda2a462a108b2433422dd745e513e2f05816761e99d6"
R3A_PREREG_COMMIT = "d989f9bdb8a9f1475734134daa58a54be6aa7f60"
ARM_A_RAW_SHA = "b53351a7085d1eeb69a2be2aee724e5a1c1cee4a23f03052bdfb4f348f076bb7"
ARM_A_RAW_LOCK_SHA = "91d618b19a84d7055ce9b5bad70acc945ed8420b3b4cc6d2a3c9cee4697fcc75"
POPULATION_SHA = "d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099"
PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"
CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
