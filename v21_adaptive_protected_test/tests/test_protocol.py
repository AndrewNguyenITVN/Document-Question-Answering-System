from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from v21.config import ACTIONS, CORE_FEATURES, SCORE_FEATURES
from v21.controller import export_tree, make_tree, matrix, predict_exported
from v21.experiment import development_decision
from v21.metrics import values
from v21.oracle import oracle_action
from v21.policy import action_pages, extract_features
from v21.statistics import cluster_bootstrap, exact_mcnemar, paired_bootstrap


def ranking(order, scores, field):
    return {"sample_id": "s", "doc_id": "d", "page_count": len(order),
            "ranking": [{"page_idx": page, "rank": rank, field: score}
                        for rank, (page, score) in enumerate(zip(order, scores), 1)]}


class ActionTests(unittest.TestCase):
    def test_exact_actions_and_protected_prefix(self):
        c, b = [7, 4, 12, 3, 9, 0], [4, 19, 7, 23, 12, 0]
        self.assertEqual(action_pages(c, b, "STOP"), [7, 4, 12])
        self.assertEqual(action_pages(c, b, "VISUAL_EXPAND"), [7, 4, 12, 3, 9])
        self.assertEqual(action_pages(c, b, "TEXT_EXPAND"), [7, 4, 12, 19, 23])

    def test_no_duplicates_max_five(self):
        for action in ACTIONS:
            selected = action_pages([0, 1, 2, 3, 4, 5], [0, 1, 2, 5, 4, 3], action)
            self.assertEqual(len(selected), len(set(selected)))
            self.assertLessEqual(len(selected), 5)

    def test_short_document(self):
        for action in ACTIONS:
            self.assertEqual(action_pages([2, 0, 1], [0, 1, 2], action)[:3], [2, 0, 1])


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.c = ranking([0, 1, 2, 3, 4], [10, 8, 7, 6, 5], "score")
        self.b = ranking([1, 4, 3, 2, 0], [.5, .4, .3, .2, .1], "page_score")

    def test_overlap_and_relative_features(self):
        f = extract_features(self.c, self.b, True, 1e-8)
        self.assertEqual(list(f), CORE_FEATURES + SCORE_FEATURES)
        self.assertEqual((f["overlap_c3_b3"], f["overlap_c3_b5"], f["overlap_c5_b5"]), (1, 3, 5))
        self.assertEqual(f["bge_unique_top5_count"], 2)
        self.assertAlmostEqual(f["colpali_gap_1_2_rel"], .2)
        self.assertAlmostEqual(f["colpali_gap_3_4_rel"], .1)
        self.assertAlmostEqual(f["colpali_top5_spread_rel"], .5)

    def test_no_text_bge_relative_zero(self):
        f = extract_features(self.c, self.b, False, 1e-8)
        self.assertEqual([f[name] for name in SCORE_FEATURES[-3:]], [0.0, 0.0, 0.0])


class OracleMetricTests(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(values([2, 9], [2, 3]), {"hit": 1.0, "recall": .5, "all_evidence": 0.0})

    def test_oracle_lexicographic(self):
        action, _ = oracle_action({"STOP": [1, 8, 9], "VISUAL_EXPAND": [1, 8, 9, 2, 7],
                                   "TEXT_EXPAND": [1, 8, 9, 2, 3]}, [1, 2, 3])
        self.assertEqual(action, "TEXT_EXPAND")

    def test_cheaper_stop_wins_tie(self):
        action, _ = oracle_action({"STOP": [1, 2, 3], "VISUAL_EXPAND": [1, 2, 3, 4, 5],
                                   "TEXT_EXPAND": [1, 2, 3, 6, 7]}, [1])
        self.assertEqual(action, "STOP")


class StatisticsAndControllerTests(unittest.TestCase):
    def test_bootstrap_deterministic(self):
        self.assertEqual(paired_bootstrap([0, 1, 0], [1, 1, 0], 100, 7),
                         paired_bootstrap([0, 1, 0], [1, 1, 0], 100, 7))

    def test_mcnemar(self):
        result = exact_mcnemar([0] * 6 + [1] * 2, [1] * 6 + [0] * 2)
        self.assertAlmostEqual(result["exact_two_sided_p"], 2 * sum(math.comb(8, i) for i in range(3)) / 2**8)

    def test_cluster_bootstrap_deterministic(self):
        args = (["a", "a", "b"], [0, 1, 0], [1, 1, 0], 100, 5)
        self.assertEqual(cluster_bootstrap(*args), cluster_bootstrap(*args))

    def test_tree_config_and_safe_export(self):
        params = {"max_depth": 2, "min_samples_leaf": 1, "criterion": "gini", "class_weight": None, "random_state": 20260825}
        rows = [{"features": {"x": x}} for x in (0, 1, 2, 3)]
        model = make_tree(params); model.fit(matrix(rows, ["x"]), ["STOP", "STOP", "TEXT_EXPAND", "TEXT_EXPAND"])
        exported = export_tree(model, ["x"])
        for row in rows:
            self.assertEqual(str(model.predict(matrix([row], ["x"]))[0]), predict_exported(exported, row["features"]))

    def test_decision_efficiency(self):
        c5 = {"overall": {"hit@selected": .9, "all_evidence_recall@selected": .65, "average_pages": 5},
              "subgroups": {"cross_page": {"all_evidence_recall@selected": .40}}}
        p2 = {"overall": {"hit@selected": .9, "all_evidence_recall@selected": .64, "average_pages": 4.2},
              "subgroups": {"cross_page": {"all_evidence_recall@selected": .38}}}
        sig = {"overall_hit_p2_minus_colpali5": {"bootstrap_95_ci": [-.01, .01],
            "mcnemar_exact": {"exact_two_sided_p": 1, "rescue": 0, "regression": 0}}}
        self.assertEqual(development_decision(c5, p2, sig)[0], "ADAPTIVE_PROTECTED_PROMISING")


if __name__ == "__main__": unittest.main()
