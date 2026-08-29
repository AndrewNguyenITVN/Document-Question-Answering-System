from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
OUTPUTS = ROOT / "outputs"

ROLLBACK = ROOT / "R2_ROLLBACK_POINT.json"
R20_PROTOCOL = ROOT / "R2_0_ANALYSIS_PROTOCOL.json"
R21_PREREGISTERED = ROOT / "R2_1_PREREGISTERED_CONFIG.json"

POPULATION = WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json"
R1_LOCK = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "QWEN3_READER_UPGRADE_RESULTS_LOCK.json"
R1_EXTRACTED = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_extracted_predictions.jsonl"
R1_METRICS = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_metrics.json"
R1_PREREGISTERED = WORKSPACE / "qwen3_reader_upgrade" / "R1_PREREGISTERED_CONFIG.json"
R1_MODEL_VERIFICATION = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_model_verification.json"
OLD_C3_EXTRACTED = WORKSPACE / "f12_final_reader64_test" / "outputs" / "f12_c3_openai_extracted.jsonl"
F13_LOCK = WORKSPACE / "f13_oracle_decomposition_test" / "outputs" / "F13_MAIN_ANALYSIS_LOCK.json"
F13_CONDITIONS = WORKSPACE / "f13_oracle_decomposition_test" / "outputs" / "f13_retrieval_conditions.jsonl"
F13_ORACLE_INPUTS = WORKSPACE / "f13_oracle_decomposition_test" / "outputs" / "f13_oracle_page_inputs.jsonl"
ANSWER_EVAL = WORKSPACE / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"

EXPECTED_TAGS = {
    "r1-qwen3-vl-8b-reader-upgrade-v1": "5dca621257953594785d9cb70ad8a72a620086bf",
    "f13-oracle-decomposition-v1": "1543ba8a00c90e3791f55cc31f9627ec5a03ae1c",
    "deployment-c3-freeze-v1": "8487be71d28ce69f43f5a3ce3541aa5dc67e9ade",
    "bfull-c3-full-v1": "2e59dcacc0d3bff65e344cd6630ca098502bfe66",
    "pc4-top4-paper-comparability-v1": "20b61fdd76724774074c62c3217019be503d6982",
}

EXPECTED_FILES = {
    R1_LOCK: "3351336de3694afe87f8afa6784a9d7a6da2a1bfd7b2501eb70147c5c522d22c",
    F13_LOCK: "616043131b21425b34c63c240de94476c5898d28765dd15f0ca27282ee0947b7",
    POPULATION: "d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099",
    R1_EXTRACTED: "66d014e56a6cb2c9b6c40e697dd8d6c9cb4587e3c9c98e9db3ae30ce5430e615",
    OLD_C3_EXTRACTED: "01c4b111307aa4518d07819f1468cce8247ac47366858a2c9af5a1e36d4777bd",
    F13_CONDITIONS: "db8654286c2231dc461dc261818b87a698bba493193526d7d89c808fdc6b2aa7",
    F13_ORACLE_INPUTS: "b7120c24f300359d3c4da515f1e73cdbc31611e9a0355507ec2de02e51061a92",
    R1_PREREGISTERED: "032f29c1593dfd2c4143edc53c071b40827162887e769e5fe0c617f566d6e377",
    R1_MODEL_VERIFICATION: "e6e1bd8aa3ee605dcd05d404d5de8be21f623e36f8a73788f184471495e56ccd",
    ANSWER_EVAL: "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e",
}

HISTORICAL = {
    "r1-qwen3-vl-8b-reader-upgrade-v1": "qwen3_reader_upgrade",
    "f13-oracle-decomposition-v1": "f13_oracle_decomposition_test",
    "deployment-c3-freeze-v1": "deployment_freeze",
    "bfull-c3-full-v1": "bfull_c3_full_v1",
    "pc4-top4-paper-comparability-v1": "pc4_top4_paper_comparability_test",
    "f12-final-reader64-v1": "f12_final_reader64_test",
}

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
CONDITIONS = ("NONE", "PARTIAL", "COMPLETE")
EXPECTED_CONDITION_COUNTS = {"NONE": 36, "PARTIAL": 27, "COMPLETE": 87}
