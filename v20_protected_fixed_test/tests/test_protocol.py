from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from v20.metrics import metric_set, sample_value
from v20.analysis import decision, document_distribution, mechanism
from v20.protected import build_full_items, construct_protected
from v20.statistics import exact_mcnemar, paired_bootstrap, transition_details


class ProtectedAlgorithmTests(unittest.TestCase):
    def test_prompt_example(self):
        c_prefix, b_prefix = [7, 4, 12, 3, 9], [4, 19, 7, 23, 12]
        c = c_prefix + [page for page in range(24) if page not in c_prefix]
        b = b_prefix + [page for page in range(24) if page not in b_prefix]
        result = construct_protected(c, b, 24)
        self.assertEqual(result["p1_top5"], [7, 4, 12, 19, 23])

    def test_protected_top3_exact_and_ordered(self):
        c, b = [3, 1, 4, 0, 2], [2, 1, 0, 4, 3]
        result = construct_protected(c, b, 5)
        self.assertEqual(result["protected_top3"], c[:3])
        self.assertEqual(result["p1_top5"][:3], c[:3])

    def test_bge_original_order_and_unique(self):
        result = construct_protected([0, 1, 2, 3, 4, 5], [1, 4, 0, 5, 3, 2], 6)
        self.assertEqual(result["bge_added_pages"], [4, 5])
        self.assertEqual(len(result["p1_top5"]), len(set(result["p1_top5"])))

    def test_deterministic_short_document_fallback(self):
        result = construct_protected([2, 0, 1], [0, 1, 2], 3)
        self.assertEqual(result["p1_top5"], [2, 0, 1])
        self.assertEqual(result["bge_added_pages"], [])
        self.assertEqual(result["full_pages"], [2, 0, 1])

    def test_full_ranking_every_page_once(self):
        result = construct_protected([4, 3, 2, 1, 0, 5], [0, 1, 2, 3, 4, 5], 6)
        self.assertEqual(sorted(result["full_pages"]), list(range(6)))
        self.assertEqual(len(set(result["full_pages"])), 6)

    def test_full_item_ranks(self):
        c, b = [0, 1, 2, 3, 4], [4, 3, 2, 1, 0]
        result = construct_protected(c, b, 5)
        items = build_full_items(result, c, b)
        self.assertEqual([item["rank"] for item in items], [1, 2, 3, 4, 5])
        self.assertEqual([item["bge_rank"] for item in items if item["selection_source"] == "bge_expansion"], [1, 2])


class MetricAndStatisticsTests(unittest.TestCase):
    def row(self, pages, gold=(2, 3), sample="x"):
        return {"sample_id": sample, "doc_id": "d", "question": "q",
                "audited_gold_pages": list(gold), "retrieved_pages": list(pages)}

    def test_hit_recall_all_evidence(self):
        row = self.row([2, 9, 8])
        self.assertEqual(sample_value(row, "hit", 3), 1.0)
        self.assertEqual(sample_value(row, "recall", 3), 0.5)
        self.assertEqual(sample_value(row, "all_evidence", 3), 0.0)

    def test_mrr(self):
        self.assertEqual(metric_set([self.row([9, 2, 3])])["mrr@5"], 0.5)

    def test_transition_rescue_regression(self):
        old = [self.row([9], (2,), "a"), self.row([2], (2,), "b")]
        new = [self.row([2], (2,), "a"), self.row([9], (2,), "b")]
        result = transition_details(old, new, "hit", 1)
        self.assertEqual((result["rescue_count"], result["regression_count"], result["net"]), (1, 1, 0))

    def test_top3_expansion_rescue_definition(self):
        old = [self.row([0, 1, 4], (3,), "a")]
        new = [self.row([0, 1, 4, 3, 2], (3,), "a")]
        self.assertEqual(transition_details(old, new, "hit", 5)["rescue_count"], 1)

    def test_bootstrap_deterministic(self):
        a = paired_bootstrap([0, 1, 0], [1, 1, 0], 1000, 7)
        b = paired_bootstrap([0, 1, 0], [1, 1, 0], 1000, 7)
        self.assertEqual(a, b)

    def test_mcnemar_known_case(self):
        result = exact_mcnemar([0] * 6 + [1] * 2, [1] * 6 + [0] * 2)
        expected = 2 * sum(math.comb(8, i) for i in range(3)) / 2**8
        self.assertAlmostEqual(result["exact_two_sided_p"], expected)

    def test_useful_bge_and_displaced_colpali_mechanism(self):
        rows = [{"sample_id": "a", "doc_id": "d", "question": "q", "audited_gold_pages": [3, 4],
                 "protected_top3": [0, 1, 2], "colpali_top5": [0, 1, 2, 3, 8],
                 "bge_added_pages": [4, 9], "p1_top5": [0, 1, 2, 4, 9]}]
        result = mechanism(rows)
        self.assertEqual(result["records"][0]["useful_bge_additions"], [4])
        self.assertEqual(result["records"][0]["displaced_useful_colpali_pages"], [3])
        self.assertEqual(result["records"][0]["condition"], "both")

    def test_decision_rule_improves(self):
        primary = {"delta": .03, "rescue": 4, "regression": 1}
        hit = {"bootstrap_95_ci": [-.01, .02], "exact_two_sided_p": .2, "rescue": 2, "regression": 3}
        outcome, _ = decision(primary, hit, {"rescue_document_count": 3})
        self.assertEqual(outcome, "PROTECTED_FIXED_IMPROVES")

    def test_decision_rule_hurts_on_hit_guardrail(self):
        primary = {"delta": .03, "rescue": 4, "regression": 1}
        hit = {"bootstrap_95_ci": [-.08, -.01], "exact_two_sided_p": .01, "rescue": 1, "regression": 8}
        outcome, _ = decision(primary, hit, {"rescue_document_count": 3})
        self.assertEqual(outcome, "PROTECTED_FIXED_HURTS")

    def test_document_distribution_keeps_zero_transition_documents(self):
        result = document_distribution({"rescues": [], "regressions": []},
                                       [{"doc_id": "a"}, {"doc_id": "b"}, {"doc_id": "b"}])
        self.assertEqual(len(result["documents"]), 2)
        self.assertTrue(all(row["rescue_count"] == row["regression_count"] == 0 for row in result["documents"]))


if __name__ == "__main__":
    unittest.main()
