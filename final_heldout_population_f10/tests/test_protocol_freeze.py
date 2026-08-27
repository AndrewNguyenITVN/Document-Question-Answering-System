import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
FREEZE = ROOT / "FINAL_PROTOCOL_FREEZE.json"
DRAFT = WORKSPACE / "v22_reader64_confirmation_test" / "outputs" / "FINAL_PROTOCOL_FREEZE_DRAFT.json"


class FinalProtocolFreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = json.loads(FREEZE.read_text(encoding="utf-8"))

    def test_01_v22_draft_hash(self):
        self.assertEqual(hashlib.sha256(DRAFT.read_bytes()).hexdigest(), self.protocol["v22_input"]["draft_sha256"])

    def test_02_selected_policy(self):
        self.assertEqual(self.protocol["selected_retrieval_policy"], "S3")

    def test_03_primary_comparator(self):
        self.assertEqual(self.protocol["primary_final_comparator"], "C5")

    def test_04_mandatory_c3(self):
        self.assertIn("C3", self.protocol["mandatory_final_baselines"])

    def test_05_reader_systems_exact(self):
        self.assertEqual(self.protocol["final_reader_systems"], ["C3", "C5", "S3"])

    def test_06_retrieval_systems_exact(self):
        self.assertEqual(self.protocol["final_retrieval_systems"], ["BGE", "C3", "C5", "equal_RRF", "P1", "S3"])

    def test_07_s3_definition(self):
        self.assertEqual(self.protocol["retrieval"]["S3"]["false_branch"], "C5")
        self.assertEqual(self.protocol["retrieval"]["S3"]["true_branch"], "P1")

    def test_08_text_available_definition(self):
        self.assertEqual(self.protocol["retrieval"]["S3"]["text_available_definition"], "Frozen B0 PyMuPDF text extraction generated at least one BGE chunk for the document.")

    def test_09_reader_revision_and_config(self):
        reader = self.protocol["reader"]
        self.assertEqual(reader["revision"], "66285546d2b821cf421d4f5eb2576359d3770cd3")
        self.assertEqual(reader["reader_config_sha256"], "21fec7d630071b019d7b17cccfc881d630a9867efde9ea7c84dfd8f88d2327a2")

    def test_10_reader_prompt(self):
        self.assertEqual(self.protocol["reader"]["reader_prompt_sha256"], "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac")

    def test_11_evaluator(self):
        evaluator = self.protocol["evaluator"]
        self.assertEqual(evaluator["requested_model"], "gpt-4o-2024-08-06")
        self.assertEqual(evaluator["prompt_sha256"], "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3")

    def test_12_page_order(self):
        self.assertIn("never sort by page_idx", self.protocol["reader"]["page_order_rule"])

    def test_13_statistics(self):
        self.assertEqual(self.protocol["statistics"]["paired_bootstrap_draws"], 10000)
        self.assertEqual(self.protocol["statistics"]["paired_seed"], 20260825)
        self.assertEqual(self.protocol["statistics"]["cluster_seed"], 20260826)

    def test_14_no_oracle_before_main(self):
        self.assertTrue(self.protocol["no_oracle_before_main_final"])


if __name__ == "__main__":
    unittest.main()
