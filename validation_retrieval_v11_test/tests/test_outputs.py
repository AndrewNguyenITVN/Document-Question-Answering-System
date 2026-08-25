from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from common import OUTPUTS, POPULATION_PATH, load_population, read_jsonl, sha256


@unittest.skipUnless((OUTPUTS / "v11_v12_acceptance.json").exists(), "retrieval outputs not generated")
class OutputAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.population = load_population()
        cls.b0 = read_jsonl(OUTPUTS / "b0_bge_full_rankings.jsonl")
        cls.b1 = read_jsonl(OUTPUTS / "b1_colpali_full_rankings.jsonl")
        cls.b2 = read_jsonl(OUTPUTS / "b2_equal_rrf_full_rankings.jsonl")

    def test_exact_population_and_order(self):
        expected = [row["sample_id"] for row in self.population]
        self.assertEqual([row["sample_id"] for row in self.b0], expected)
        self.assertEqual([row["sample_id"] for row in self.b1], expected)
        self.assertEqual([row["sample_id"] for row in self.b2], expected)

    def test_full_page_coverage(self):
        for rows in (self.b0, self.b1, self.b2):
            for row in rows:
                self.assertEqual([item["rank"] for item in row["ranking"]], list(range(1, row["page_count"] + 1)))
                self.assertEqual(sorted(item["page_idx"] for item in row["ranking"]), list(range(row["page_count"])))

    def test_rrf_formula_and_order(self):
        for row in self.b2:
            keys = []
            for item in row["ranking"]:
                expected = 1 / (60 + item["bge_rank"]) + 1 / (60 + item["colpali_rank"])
                self.assertTrue(math.isclose(item["rrf_score"], expected, rel_tol=0, abs_tol=1e-15))
                keys.append((-item["rrf_score"], item["best_individual_rank"], item["page_idx"]))
            self.assertEqual(keys, sorted(keys))

    def test_manifest_population_hash(self):
        manifest = json.loads((OUTPUTS / "v11_v12_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["population"]["sha256"], sha256(POPULATION_PATH))
        self.assertEqual(manifest["protocol"]["reader_runs"], 0)
        self.assertEqual(manifest["protocol"]["api_runs"], 0)

    def test_acceptance_all_pass(self):
        acceptance = json.loads((OUTPUTS / "v11_v12_acceptance.json").read_text(encoding="utf-8"))
        self.assertTrue(acceptance["all_pass"])
        self.assertTrue(all(acceptance["checks"].values()))

    def test_primary_result_is_consistent(self):
        comparison = json.loads((OUTPUTS / "v11_three_way_comparison.json").read_text(encoding="utf-8"))
        self.assertEqual(comparison["decision"], "RRF_HURTS_COLPALI")
        self.assertLess(comparison["systems"]["hit@3"]["delta_b2_minus_b1"], 0)


if __name__ == "__main__":
    unittest.main()
