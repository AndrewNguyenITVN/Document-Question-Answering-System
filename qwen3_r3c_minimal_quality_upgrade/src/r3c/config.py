from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]; WORKSPACE=ROOT.parent; OUTPUTS=ROOT/"outputs"; CACHE=ROOT/"cache"
ROLLBACK=ROOT/"R3C_ROLLBACK_POINT.json"; PREREG=ROOT/"R3C_PREREGISTERED_CONFIG.json"; REPORT=ROOT/"QWEN3_R3C_MINIMAL_QUALITY_UPGRADE_REPORT.md"
PAGE_MANIFEST=OUTPUTS/"r3c_arm_a_page_manifest.jsonl"; REGION_MANIFEST=OUTPUTS/"r3c_arm_a_region_manifest.jsonl"; CACHE_MANIFEST=OUTPUTS/"r3c_arm_a_region_cache_manifest.json"; SELECTED=OUTPUTS/"r3c_arm_a_selected_roi.jsonl"
ARM_A_FEASIBILITY=OUTPUTS/"r3c_arm_a_feasibility.json"; ARM_B_GATE=OUTPUTS/"r3c_arm_b_technical_gate.json"
ARM_A_RAW=OUTPUTS/"r3c_arm_a_raw_predictions.jsonl"; ARM_B_RAW=OUTPUTS/"r3c_arm_b_raw_predictions.jsonl"; ARM_A_LOCK=OUTPUTS/"R3C_ARM_A_RAW_LOCK.json"; ARM_B_LOCK=OUTPUTS/"R3C_ARM_B_RAW_LOCK.json"
EXTRACTED=OUTPUTS/"r3c_evaluated_predictions.jsonl"; EVAL_LOCK=OUTPUTS/"R3C_EVALUATED_LOCK.json"
R1=WORKSPACE/"qwen3_reader_upgrade"; R1_RAW=R1/"outputs"/"qwen3_c3_raw_predictions.jsonl"; R1_RAW_LOCK=R1/"outputs"/"QWEN3_C3_RAW_LOCK.json"; R1_EXTRACTED=R1/"outputs"/"qwen3_extracted_predictions.jsonl"; R1_METRICS=R1/"outputs"/"qwen3_metrics.json"; R1_MODEL=R1/"outputs"/"qwen3_model_verification.json"
POPULATION=WORKSPACE/"final_heldout_population_f10"/"outputs"/"final_heldout_population.json"; PDF_ROOT=WORKSPACE/"b1_m3docrag_test"/"data"/"MMLongBench-Doc"/"documents"
R3A=WORKSPACE/"qwen3_r3a_bottleneck_intervention"; R3A_CANDIDATES=R3A/"outputs"/"r3a_roi_candidate_manifest.jsonl"; R3A_EMBEDDINGS=R3A/"cache"/"roi_embeddings"
R3BA=WORKSPACE/"qwen3_r3b_auto_roi_evaluation"; R3BA_LOCK=R3BA/"outputs"/"R3B_A_MAIN_RESULTS_LOCK.json"
VALIDATION_C3=WORKSPACE/"v22_reader64_confirmation_test"/"outputs"/"v22_c3_raw_predictions.jsonl"
PROMPT_B=ROOT/"prompts"/"arm_b_evidence_prompt.txt"; EXTRACTION_PROMPT=WORKSPACE/"b1_m3docrag_test"/"eval"/"prompt_for_answer_extraction.md"; ANSWER_EVAL=WORKSPACE/"b1_m3docrag_test"/"src"/"b1_m3docrag"/"answer_eval.py"; ENV_PATH=WORKSPACE/"b1_m3docrag_test"/".env"
START="b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"; R1_TAG="r1-qwen3-vl-8b-reader-upgrade-v1"; R1_TARGET="5dca621257953594785d9cb70ad8a72a620086bf"; R2_TAG="r2-qwen3-oracle-decomposition-v1"; R2_TARGET="f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"; R3BA_TAG="r3b-a-locked-auto-roi-evaluation-v1"
R3BA_LOCK_SHA="db5136d05397fdb8b107ba3188ee618f76f35ce295b0e5a1c9f3970a3a5360b4"; R1_RAW_SHA="33650a50596994c7ebd880442c4d39f8832fc8c5e8ce6e0431e0a9592ca2c184"; R1_EXTRACTED_SHA="66d014e56a6cb2c9b6c40e697dd8d6c9cb4587e3c9c98e9db3ae30ce5430e615"; POP_SHA="d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099"
QWEN_REV="0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"; COLPALI_BACKBONE_REV="30ab955d073de4a91dc5a288e8c97226647e3e5a"; COLPALI_ADAPTER_REV="6e6cf48566f6fbb8eb429a4bf90f39006d703317"; EVAL_PROMPT_SHA="ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"; SCORER_SHA="a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"
CATEGORIES=("single_page","cross_page","text_layout","table","chart_figure")
