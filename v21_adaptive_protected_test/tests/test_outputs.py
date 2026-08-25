from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from v21.config import ACTIONS, OUTPUTS, config
from v21.io_utils import read_jsonl
from v21.oracle import oracle_action
from v21.policy import all_actions, pages
from v21.config import BGE_RANKINGS, COLPALI_RANKINGS, POPULATION


@unittest.skipUnless((OUTPUTS / "v21_oof_predictions.jsonl").exists(), "V2.1 outputs not generated")
class OutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = config(); cls.pred = read_jsonl(OUTPUTS / "v21_oof_predictions.jsonl")
        cls.features = read_jsonl(OUTPUTS / "v21_features.jsonl")
        cls.labels = read_jsonl(OUTPUTS / "v21_oracle_action_labels.jsonl")
        cls.folds = json.loads((OUTPUTS / "v21_group_folds.json").read_text(encoding="utf-8"))

    def test_required_artifacts_parse(self):
        names = ["v21_feature_availability.json", "v21_group_folds.json", "v21_oracle_policy_upper_bound.json",
            "v21_text_availability_gate.json", "v21_oof_metrics.json", "v21_action_confusion.json",
            "v21_vs_colpali3.json", "v21_vs_colpali5.json", "v21_vs_p1.json", "v21_quality_cost_frontier.json",
            "v21_significance.json", "v21_final_controller.json", "v21_resource_telemetry.json",
            "v21_experiment_manifest.json", "v21_acceptance_verification.json"]
        for name in names: json.loads((OUTPUTS / name).read_text(encoding="utf-8"))

    def test_oof_exactly_once_and_no_gold_fields(self):
        self.assertEqual(len(self.pred), len({row["sample_id"] for row in self.pred}))
        self.assertEqual(len(self.pred), 150)
        forbidden = {"gold_pages", "audited_gold_pages", "oracle_action", "evidence_sources"}
        for row in self.pred:
            self.assertFalse(set(row) & forbidden)
            self.assertEqual(set(row["features"]), set(self.cfg["features"]))

    def test_oof_pages_match_predicted_action_and_prefix(self):
        col, bge = read_jsonl(COLPALI_RANKINGS), read_jsonl(BGE_RANKINGS)
        outputs = {c["sample_id"]: all_actions(pages(c), pages(b)) for c, b in zip(col, bge)}
        for row in self.pred:
            self.assertEqual(row["action_pages"], outputs[row["sample_id"]][row["predicted_action"]])
            self.assertEqual(row["action_pages"][:3], outputs[row["sample_id"]]["STOP"])

    def test_oracle_labels_recompute_exactly(self):
        pop = json.loads(POPULATION.read_text(encoding="utf-8")); col = read_jsonl(COLPALI_RANKINGS); bge = read_jsonl(BGE_RANKINGS)
        expected = {}
        for p, c, b in zip(pop, col, bge):
            expected[p["sample_id"]] = oracle_action(all_actions(pages(c), pages(b)), p["audited_evidence_pages"])[0]
        self.assertEqual({row["sample_id"]: row["oracle_action"] for row in self.labels}, expected)

    def test_tree_config_and_cv_audit(self):
        final = json.loads((OUTPUTS / "v21_final_controller.json").read_text(encoding="utf-8"))
        self.assertEqual(final["parameters"], self.cfg["controller"])
        metrics = json.loads((OUTPUTS / "v21_oof_metrics.json").read_text(encoding="utf-8"))
        audit = metrics["P2_OOF"]["cv_audit"]
        self.assertTrue(audit["training_labels_from_train_fold_only"])
        self.assertTrue(audit["test_predictions_created_before_gold_scoring"])
        self.assertEqual(len(audit["fold_models"]), 5)

    def test_confusion_and_action_distribution(self):
        confusion = json.loads((OUTPUTS / "v21_action_confusion.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(sum(row.values()) for row in confusion["confusion_matrix_predicted_rows_oracle_columns"].values()), 150)
        metrics = json.loads((OUTPUTS / "v21_oof_metrics.json").read_text(encoding="utf-8"))["P2_OOF"]["overall"]
        self.assertEqual(sum(item["count"] for item in metrics["action_distribution"].values()), 150)

    def test_protected_no_regression_from_c3(self):
        comparison = json.loads((OUTPUTS / "v21_vs_colpali3.json").read_text(encoding="utf-8"))
        self.assertEqual(comparison["metrics"]["hit"]["regressed_count"], 0)
        self.assertEqual(comparison["metrics"]["recall"]["regressed_count"], 0)

    def test_statistical_protocol(self):
        sig = json.loads((OUTPUTS / "v21_significance.json").read_text(encoding="utf-8"))
        self.assertEqual(sig["overall_hit_p2_minus_colpali5"]["draws"], 10000)
        self.assertIn("mcnemar_exact", sig["overall_hit_p2_minus_colpali5"])
        self.assertEqual(sig["cross_page_all_evidence_p2_minus_colpali5"]["document_cluster_bootstrap"]["draws"], 10000)

    def test_resource_and_stop_boundary(self):
        resource = json.loads((OUTPUTS / "v21_resource_telemetry.json").read_text(encoding="utf-8"))
        for key in ("gpu_used", "model_loading", "retriever_rerun", "reader_run", "api_used"):
            self.assertFalse(resource[key])
        self.assertFalse((ROOT.parent / "v22_reader64_test").exists())

    def test_decision_not_reinterpreted(self):
        acceptance = json.loads((OUTPUTS / "v21_acceptance_verification.json").read_text(encoding="utf-8"))
        self.assertEqual(acceptance["decision"], "ADAPTIVE_PROTECTED_HURTS")
        self.assertTrue(acceptance["decision_checks"]["supported_hit_degradation"])


if __name__ == "__main__": unittest.main()
