from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from v20.config import OUTPUTS
from v20.io_utils import read_jsonl


@unittest.skipUnless((OUTPUTS / "v20_acceptance_verification.json").exists(), "V2.0 outputs not generated")
class GeneratedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_jsonl(OUTPUTS / "v20_protected_full_rankings.jsonl")

    def test_150_rows_and_unique_ids(self):
        self.assertEqual(len(self.rows), 150)
        self.assertEqual(len({row["sample_id"] for row in self.rows}), 150)

    def test_top3_and_budget(self):
        for row in self.rows:
            self.assertEqual(row["p1_top5"][:3], row["colpali_top5"][:3])
            self.assertEqual(len(row["p1_top5"]), min(5, row["page_count"]))
            self.assertEqual(len(row["p1_top5"]), len(set(row["p1_top5"])))

    def test_added_pages_follow_bge_order(self):
        for row in self.rows:
            ranks = [item["bge_rank"] for item in row["bge_added_page_ranks"]]
            self.assertEqual(ranks, sorted(ranks))
            self.assertFalse(set(row["bge_added_pages"]) & set(row["protected_top3"]))

    def test_full_ranking(self):
        for row in self.rows:
            pages = [item["page_idx"] for item in row["full_p1_ranking"]]
            self.assertEqual(len(pages), row["page_count"])
            self.assertEqual(sorted(pages), list(range(row["page_count"])))
            self.assertEqual(len(pages), len(set(pages)))

    def test_sanity_metrics_top1_top3_identical(self):
        metrics = json.loads((OUTPUTS / "v20_protected_metrics.json").read_text(encoding="utf-8"))
        c5, p1 = metrics["b1_colpali_c5"], metrics["p1_colpali3_bge2"]
        for scope in ["overall", *c5["categories"]]:
            left = c5[scope] if scope == "overall" else c5["categories"][scope]
            right = p1[scope] if scope == "overall" else p1["categories"][scope]
            for key in ("hit@1", "hit@3", "recall@1", "recall@3", "all_evidence_recall@3"):
                self.assertEqual(left[key], right[key])

    def test_json_outputs_and_acceptance(self):
        required = ["v20_protected_metrics.json", "v20_vs_colpali5.json", "v20_rescue_regression.json",
                    "v20_top3_expansion_rescue.json", "v20_slot_mechanism_analysis.json",
                    "v20_document_distribution.json", "v20_text_availability_diagnostic.json",
                    "v20_significance.json", "v20_experiment_manifest.json", "v20_acceptance_verification.json"]
        for name in required:
            json.loads((OUTPUTS / name).read_text(encoding="utf-8"))
        acceptance = json.loads((OUTPUTS / "v20_acceptance_verification.json").read_text(encoding="utf-8"))
        self.assertTrue(acceptance["all_pass"])
        self.assertTrue(all(acceptance["checks"].values()))

    def test_no_gpu_or_model_run(self):
        telemetry = json.loads((OUTPUTS / "v20_resource_telemetry.json").read_text(encoding="utf-8"))
        self.assertFalse(telemetry["gpu_used"])
        self.assertFalse(telemetry["model_loading"])
        self.assertFalse(telemetry["retriever_rerun"])


if __name__ == "__main__":
    unittest.main()
