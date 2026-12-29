import json
import random
import tempfile
import unittest
import zipfile
from pathlib import Path

from app.rgb import (
    build_rgb_case,
    rgb_contains_all_answers,
    score_rgb_prediction,
    select_rgb_tasks,
    summarize_rgb,
)
from app.scifact import (
    SciFactBM25,
    beir_query_metrics,
    load_qrels,
    reciprocal_rank_fusion,
    safe_extract_zip,
    summarize_scifact,
)


class SciFactMetricsTest(unittest.TestCase):
    def test_beir_binary_metrics_match_expected_ranking(self):
        metrics = beir_query_metrics({"d1": 1.0, "d2": 1.0}, ["d1", "noise", "d2"])
        self.assertEqual(metrics["recallAt10"], 1.0)
        self.assertEqual(metrics["recallAt100"], 1.0)
        self.assertEqual(metrics["mrrAt10"], 1.0)
        self.assertAlmostEqual(metrics["mapAt10"], (1.0 + 2 / 3) / 2, places=5)
        self.assertEqual(metrics["precisionAt10"], 0.2)

    def test_summary_uses_ndcg_as_primary_score(self):
        summary = summarize_scifact([{
            "ndcgAt10": 0.7, "mapAt10": 0.6, "recallAt10": 0.8,
            "recallAt100": 1.0, "precisionAt10": 0.1, "mrrAt10": 0.5,
            "latencyMs": {"total": 12},
        }])
        self.assertEqual(summary["primaryMetric"], "BEIR nDCG@10")
        self.assertEqual(summary["primaryScore"], 0.7)
        self.assertIsNone(summary["answerAccuracy"])

    def test_official_qrels_schema_is_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.tsv"
            path.write_text("query-id\tcorpus-id\tscore\nq1\td1\t1\n", encoding="utf-8")
            self.assertEqual(load_qrels(path), {"q1": {"d1": 1.0}})

    def test_zip_slip_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "bad.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("../escape.txt", "bad")
            with zipfile.ZipFile(archive) as bundle:
                with self.assertRaises(RuntimeError):
                    safe_extract_zip(bundle, Path(directory) / "out")

    def test_bm25_ranks_matching_document_first(self):
        index = SciFactBM25([
            {"_id": "noise", "title": "Ocean", "text": "Salt water and waves."},
            {"_id": "match", "title": "Biomarker", "text": "Specific protein biomarker predicts disease."},
        ])
        self.assertEqual(index.search("protein biomarker", 2)[0], "match")

    def test_rrf_rewards_agreement_between_dense_and_sparse(self):
        fused = reciprocal_rank_fusion(
            ["dense-only", "shared", "tail"],
            ["sparse-only", "shared", "other"],
            depth=3,
            rank_constant=60,
        )
        self.assertEqual(fused[0], "shared")


class RGBProtocolTest(unittest.TestCase):
    def test_official_alias_and_multi_fact_matching(self):
        truth = [["2 January 2022", "January 2, 2022"], "Frank Marshall"]
        self.assertTrue(rgb_contains_all_answers("Frank Marshall; January 2, 2022", truth))
        self.assertFalse(rgb_contains_all_answers("January 2, 2022", truth))

    def test_rejection_accepts_benchmark_abstention(self):
        score = score_rgb_prediction("rejection", "Not answerable.", [["gold"]])
        self.assertEqual(score["correct"], 1)
        self.assertTrue(score["rejected"])

    def test_noise_case_preserves_controlled_passage_count(self):
        sample = {
            "query": "Q", "answer": [["A"]],
            "positive": ["p1", "p2", "p3"],
            "negative": [f"n{i}" for i in range(10)],
        }
        _question, _answer, docs = build_rgb_case(sample, "noise", 5, 0.8, 0, random.Random(42))
        self.assertEqual(len(docs), 5)
        self.assertEqual(sum(doc.startswith("p") for doc in docs), 1)

    def test_all_track_sampling_is_balanced_and_reproducible(self):
        tasks = [
            {"track": track, "sample": {"id": index}}
            for track in ("noise", "rejection", "integration", "counterfactual")
            for index in range(10)
        ]
        first = select_rgb_tasks(tasks, 8, "random", 42, "all")
        second = select_rgb_tasks(tasks, 8, "random", 42, "all")
        self.assertEqual(first, second)
        self.assertEqual({track: sum(row["track"] == track for row in first) for track in {row["track"] for row in first}}, {
            "noise": 2, "rejection": 2, "integration": 2, "counterfactual": 2,
        })

    def test_rgb_summary_keeps_track_metrics_separate(self):
        summary = summarize_rgb([
            {"track": "noise", "correct": 1, "latencyMs": {"total": 10}},
            {"track": "rejection", "correct": 0, "rejected": False, "latencyMs": {"total": 10}},
        ])
        self.assertEqual(summary["primaryScore"], 0.5)
        self.assertEqual(len(summary["rgbTracks"]), 2)


if __name__ == "__main__":
    unittest.main()
