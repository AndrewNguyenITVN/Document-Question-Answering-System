from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"
CACHE = ROOT / "cache"
ROI_IMAGES = CACHE / "roi_288dpi"
ROI_EMBEDDINGS = CACHE / "roi_embeddings"

R2 = WORKSPACE / "qwen3_r2_bottleneck_analysis"
R2_LOCK = R2 / "outputs" / "QWEN3_R2_MAIN_RESULTS_LOCK.json"
R2_MANIFEST = R2 / "outputs" / "qwen3_oracle_input_manifest.jsonl"
R2_EXTRACTED = R2 / "outputs" / "qwen3_oracle_extracted.jsonl"
R2_METRICS = R2 / "outputs" / "qwen3_oracle_metrics.json"
R2_TELEMETRY = R2 / "outputs" / "qwen3_r2_resource_telemetry.json"
POPULATION = WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
PDF_ROOT = WORKSPACE / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "documents"
R1_PREREGISTERED = WORKSPACE / "qwen3_reader_upgrade" / "R1_PREREGISTERED_CONFIG.json"
R1_MODEL_VERIFICATION = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_model_verification.json"
ANSWER_EVAL = WORKSPACE / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = WORKSPACE / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = WORKSPACE / "b1_m3docrag_test" / ".env"

ROLLBACK = ROOT / "R3A_ROLLBACK_POINT.json"
ABORTED = ROOT / "R3_0_ABORTED_STATUS.json"
PREREG = ROOT / "R3A_PREREGISTERED_CONFIG.json"
ARM_B_AMENDMENT_1 = ROOT / "R3A_ARM_B_AMENDMENT_1.json"
ARM_B_AMENDMENT = ROOT / "R3A_ARM_B_AMENDMENT_2.json"
CANDIDATES = OUTPUTS / "r3a_roi_candidate_manifest.jsonl"
SELECTED = OUTPUTS / "r3a_roi_selected_regions.jsonl"
FEASIBILITY = OUTPUTS / "r3a_roi_feasibility.json"
ROI_RAW = OUTPUTS / "r3a_roi_raw_predictions.jsonl"
ROI_RAW_LOCK = OUTPUTS / "R3A_ROI_RAW_LOCK.json"
REASONING_EVIDENCE = OUTPUTS / "r3a_reasoning_evidence.jsonl"
SUPERSEDED_REASONING_ATTEMPT = OUTPUTS / "r3a_reasoning_attempt_pre_amendment.jsonl"
SUPERSEDED_REASONING_AMENDMENT_1 = OUTPUTS / "r3a_reasoning_attempt_amendment_1.jsonl"
REASONING_RAW = OUTPUTS / "r3a_reasoning_raw_predictions.jsonl"
REASONING_RAW_LOCK = OUTPUTS / "R3A_REASONING_RAW_LOCK.json"
EXTRACTED = OUTPUTS / "r3a_extracted_predictions.jsonl"

R1_TAG = "r1-qwen3-vl-8b-reader-upgrade-v1"
R2_TAG = "r2-qwen3-oracle-decomposition-v1"
R2_COMMIT = "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"
R2_LOCK_SHA = "998521f4b30bcf64bf8bda2a462a108b2433422dd745e513e2f05816761e99d6"
R3_FREEZE_COMMIT = "90e6b9dd7cbfc7fb70a7636709ed56ae64fea935"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
COLPALI_BACKBONE_REVISION = "30ab955d073de4a91dc5a288e8c97226647e3e5a"
COLPALI_ADAPTER_REVISION = "6e6cf48566f6fbb8eb429a4bf90f39006d703317"
COLPALI_BACKBONE = "vidore/colpaligemma-3b-pt-448-base"
COLPALI_ADAPTER = "vidore/colpali-v1.2"
EVALUATOR_PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
