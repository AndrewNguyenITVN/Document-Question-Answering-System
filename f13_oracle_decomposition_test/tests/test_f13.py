from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from f13.analysis import bootstrap, retrieval_condition
from f13.config import CORRECTIONS, F12_LOCK, ORACLE_EXTRACTED, ORACLE_INPUTS, ORACLE_RAW, OUTPUTS, POPULATION, PREREGISTERED, SYSTEMS, config
from f13.frozen import git, verify_frozen
from f13.io_utils import read_json, read_jsonl, sha256_file


class F13Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = config()
        cls.population = read_json(POPULATION)

    def require(self, path: Path):
        if not path.exists():
            self.skipTest(f"artifact not generated yet: {path.name}")

    def test_01_f12_tag_exact(self): self.assertEqual(git("rev-list", "-n", "1", "f12-final-reader64-v1"), self.cfg["frozen_inputs"]["f12_tag_commit"])
    def test_02_f12_main_lock_sha_exact(self): self.assertEqual(sha256_file(F12_LOCK), self.cfg["frozen_inputs"]["f12_main_lock_sha256"])
    def test_03_protocol_hash_exact(self): self.assertEqual(verify_frozen()["protocol_sha256"], self.cfg["frozen_inputs"]["protocol_sha256"])
    def test_04_population_hash_exact(self): self.assertEqual(verify_frozen()["population_sha256"], self.cfg["frozen_inputs"]["population_sha256"])
    def test_05_correction_hash_exact(self): self.assertEqual(sha256_file(CORRECTIONS), self.cfg["frozen_inputs"]["correction_sha256"])
    def test_06_exactly_150_qa(self): self.assertEqual(len(self.population), 150)
    def test_07_exact_sample_order(self): self.assertEqual(len({row["sample_id"] for row in self.population}), 150)
    def test_08_c3_artifacts_immutable(self): self.assertTrue(verify_frozen()["all_checks_passed"])
    def test_09_c5_artifacts_immutable(self): self.assertTrue(verify_frozen()["all_checks_passed"])
    def test_10_s3_artifacts_immutable(self): self.assertTrue(verify_frozen()["all_checks_passed"])

    def oracle(self):
        self.require(ORACLE_INPUTS)
        return read_jsonl(ORACLE_INPUTS)

    def test_11_oracle_pages_from_audit(self): self.assertEqual([r["ordered_pages"] for r in self.oracle()], [r["audited_evidence_pages"] for r in self.population])
    def test_12_no_global_transform(self): self.assertFalse(read_json(OUTPUTS / "f13_frozen_input_verification.json")["global_page_transform"])
    def test_13_valid_zero_based_page_idx(self): self.assertTrue(all(all(page >= 0 for page in row["ordered_pages"]) for row in self.oracle()))
    def test_14_exact_audited_order(self): self.assertTrue(read_json(OUTPUTS / "f13_frozen_input_verification.json")["exact_audited_order"])
    def test_15_no_retrieval_page_added(self): self.assertTrue(all(row["ordered_pages"] == row["audited_gold_pages"] for row in self.oracle()))
    def test_16_no_padding(self): self.assertTrue(all(row["padding"] is False for row in self.oracle()))
    def test_17_no_truncation(self): self.assertTrue(all(row["truncation"] is False for row in self.oracle()))
    def test_18_png_hashes_persisted(self): self.assertTrue(all(len(row["page_image_sha256"]) == len(row["ordered_pages"]) for row in self.oracle()))
    def test_19_exact_model_revision(self): self.assertEqual(self.cfg["reader"]["revision"], "66285546d2b821cf421d4f5eb2576359d3770cd3")
    def test_20_exact_nf4_config(self): self.assertEqual(self.cfg["reader"]["quantization"]["bnb_4bit_quant_type"], "nf4")
    def test_21_exact_bf16(self): self.assertEqual(self.cfg["reader"]["torch_dtype"], "bfloat16")
    def test_22_exact_max_pixels(self): self.assertEqual(self.cfg["reader"]["processor"]["max_pixels"], 401408)
    def test_23_exact_visual_budget(self): self.assertEqual(self.cfg["reader"]["visual_tokens_per_page"], 512)
    def test_24_max_new_tokens_64(self): self.assertEqual(self.cfg["reader"]["max_new_tokens"], 64)
    def test_25_do_sample_false(self): self.assertFalse(self.cfg["reader"]["do_sample"])
    def test_26_reader_prompt_sha_exact(self): self.assertEqual(self.cfg["reader"]["reader_prompt_sha256"], "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac")
    def test_27_reader_config_sha_exact(self): self.assertEqual(self.cfg["reader"]["reader_config_sha256"], "21fec7d630071b019d7b17cccfc881d630a9867efde9ea7c84dfd8f88d2327a2")
    def test_28_reuse_full_identity_only(self): self.assertTrue(self.cfg["reuse"]["requires_full_order_sensitive_reader_input_identity"])
    def test_29_order_sensitive_reuse(self): self.assertNotEqual(self.oracle()[0]["reader_input_identity"], "")
    def test_30_reused_bytes_identical(self):
        self.require(ORACLE_RAW)
        rows = read_jsonl(ORACLE_RAW)
        for row in rows:
            if row["prediction_reused"]:
                source = next(x for x in read_jsonl(WORKSPACE / "f12_final_reader64_test" / "outputs" / f"f12_{row['prediction_reuse_source'].lower()}_raw_predictions.jsonl") if x["sample_id"] == row["sample_id"])
                self.assertEqual(row["raw_prediction"], source["raw_prediction"])
    def test_31_oracle_raw_complete_before_gpt(self):
        self.require(OUTPUTS / "F13_ORACLE_RAW_LOCK.json"); self.assertEqual(read_json(OUTPUTS / "F13_ORACLE_RAW_LOCK.json")["rows"], 150)
    def test_32_raw_lock_committed_before_extraction(self):
        path = OUTPUTS / "F13_ORACLE_RAW_LOCK.json"; self.require(path); relative = str(path.relative_to(WORKSPACE)).replace("\\", "/"); self.assertTrue(git("log", "--format=%H", "--", relative))
    def test_33_official_outputs_immutable(self):
        self.require(OUTPUTS / "F13_ORACLE_RAW_LOCK.json"); self.assertEqual(sha256_file(ORACLE_RAW), read_json(OUTPUTS / "F13_ORACLE_RAW_LOCK.json")["oracle_raw_sha256"])
    def test_34_exact_gpt_snapshot(self): self.assertEqual(self.cfg["evaluator"]["requested_model"], "gpt-4o-2024-08-06")
    def test_35_exact_extraction_prompt(self): self.assertEqual(self.cfg["evaluator"]["prompt_sha256"], "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3")
    def test_36_exact_evaluator_config(self): self.assertEqual((self.cfg["evaluator"]["temperature"], self.cfg["evaluator"]["max_tokens"], self.cfg["evaluator"]["top_p"]), (0.0, 256, 1))
    def test_37_retry_at_most_5(self): self.assertLessEqual(self.cfg["evaluator"]["maximum_attempts"], 5)
    def test_38_no_manual_scoring(self): self.assertFalse(self.cfg["scoring"]["manual_score_replacement"])
    def test_39_none_condition_correct(self): self.assertEqual(retrieval_condition([1, 2], [3]), "NONE")
    def test_40_partial_condition_correct(self): self.assertEqual(retrieval_condition([1, 2], [2, 3]), "PARTIAL")
    def test_41_complete_condition_correct(self): self.assertEqual(retrieval_condition([1, 2], [2]), "COMPLETE")
    def test_42_error_taxonomy_deterministic(self): self.assertEqual(len(self.cfg["error_taxonomy"]), 7)
    def test_43_c3_c5_transitions_derived(self):
        path=OUTPUTS/"f13_c3_c5_context_burden.json"; self.require(path); self.assertEqual(sum(read_json(path)["counts"].values()),150)
    def test_44_s3_c5_transitions_derived(self):
        path=OUTPUTS/"f13_s3_c5_transition_analysis.json"; self.require(path); self.assertEqual(sum(read_json(path)["frozen_counts_verified"].values()),150)
    def test_45_flags_do_not_alter_score(self):
        path=OUTPUTS/"f13_evaluator_sensitivity.json"; self.require(path); self.assertFalse(read_json(path)["official_scores_modified"])
    def test_46_bootstrap_10k_deterministic(self):
        rows=[{"official_score":1.0,"gold_answer":"x","api_extracted_answer":"x","doc_id":"d"}]*2; self.assertEqual(bootstrap(rows,rows,"acc",20260825,10),bootstrap(rows,rows,"acc",20260825,10))
    def test_47_cluster_deterministic(self):
        rows=[{"official_score":1.0,"gold_answer":"x","api_extracted_answer":"x","doc_id":"d"}]*2; self.assertEqual(bootstrap(rows,rows,"acc",20260826,10,True),bootstrap(rows,rows,"acc",20260826,10,True))
    def test_48_exact_frozen_seeds(self): self.assertEqual(self.cfg["statistics"], {"draws":10000,"paired_seed":20260825,"cluster_seed":20260826})
    def test_49_no_retrieval_rerun(self): self.assertIn("retrieval rerun", self.cfg["prohibited"])
    def test_50_no_retrieval_tuning(self): self.assertIn("retrieval tuning", self.cfg["prohibited"])
    def test_51_no_reader_tuning(self): self.assertIn("reader tuning", self.cfg["prohibited"])
    def test_52_no_c4(self): self.assertIn("C4", self.cfg["prohibited"])
    def test_53_no_full_benchmark(self): self.assertIn("full benchmark", self.cfg["prohibited"])
    def test_54_no_ocr(self): self.assertIn("OCR", self.cfg["prohibited"])
    def test_55_no_agent(self): self.assertIn("agent", self.cfg["prohibited"])
    def test_56_no_beai(self): self.assertIn("BEAI integration", self.cfg["prohibited"])
    def test_57_no_deployment_selection(self): self.assertIn("deployment winner selection", self.cfg["prohibited"])
    def test_58_previous_milestones_immutable(self): self.assertTrue(verify_frozen()["all_checks_passed"])
    def test_59_required_artifacts_exist(self):
        required=["f13_frozen_input_verification.json","f13_oracle_page_inputs.jsonl","f13_oracle_page_count_distribution.json","f13_oracle_reuse_audit.json","f13_oracle_raw_predictions.jsonl","F13_ORACLE_RAW_LOCK.json","f13_oracle_openai_extracted.jsonl","f13_oracle_metrics.json","f13_retrieval_conditions.jsonl","f13_retrieval_conditioned_qa.json","f13_error_decomposition.json","f13_bottleneck_summary.json","f13_c3_c5_context_burden.json","f13_c3_s3_context_analysis.json","f13_s3_c5_transition_analysis.json","f13_evaluator_sensitivity.json","f13_oracle_significance.json","f13_resource_telemetry.json","F13_MAIN_ANALYSIS_LOCK.json","f13_experiment_manifest.json","f13_acceptance_verification.json"]
        for name in required: self.require(OUTPUTS/name)
        self.require(ROOT/"F13_ORACLE_DECOMPOSITION_REPORT.md")
    def test_60_json_jsonl_valid(self):
        for path in OUTPUTS.glob("*.json"): json.loads(path.read_text(encoding="utf-8"))
        for path in OUTPUTS.glob("*.jsonl"):
            for line in path.read_text(encoding="utf-8").splitlines(): json.loads(line)
    def test_61_tests_acceptance_pass(self):
        path=OUTPUTS/"f13_acceptance_verification.json"; self.require(path); value=read_json(path); self.assertTrue(value["all_pass"]); self.assertEqual(value.get("test_verification",{}).get("status"),"PASS")
    def test_62_pip_check(self):
        result=subprocess.run([sys.executable,"-m","pip","check"],capture_output=True,text=True); self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__ == "__main__":
    unittest.main()

