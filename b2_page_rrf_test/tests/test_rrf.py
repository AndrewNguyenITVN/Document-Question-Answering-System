from __future__ import annotations

import json
import unittest

from b2_rrf.analysis import is_all_evidence, is_hit, union_diagnostic
from b2_rrf.config import B0_RETRIEVAL, B1_RETRIEVAL, CORRECTION_REGISTRY
from b2_rrf.io_utils import read_jsonl
from b2_rrf.metrics import retrieval_metrics
from b2_rrf.rrf import canonical_page_key, fuse_rankings, rrf_component, validate_ranking


def ranking(sample="s", doc="d.pdf", pages=(0, 1, 2), question="q"):
    return {
        "sample_id": sample, "doc_id": doc, "question": question,
        "raw_gold_pages": [1], "audited_gold_pages": [1], "evidence_sources": ["Table"],
        "page_count": len(pages), "ranking": [{"page_idx": page, "rank": rank} for rank, page in enumerate(pages, 1)],
    }


class RRFTests(unittest.TestCase):
    def test_formula_correctness(self):
        self.assertAlmostEqual(rrf_component(1, 60, 1) + rrf_component(4, 60, 1), 1 / 61 + 1 / 64)

    def test_rank_is_one_based(self):
        with self.assertRaisesRegex(ValueError, "1-based"):
            rrf_component(0, 60, 1)

    def test_missing_rank_is_zero(self):
        self.assertEqual(rrf_component(None, 60, 1), 0.0)

    def test_canonical_key_includes_document(self):
        self.assertNotEqual(canonical_page_key("a.pdf", 1), canonical_page_key("b.pdf", 1))

    def test_deterministic_tie_break(self):
        fused = fuse_rankings(ranking(pages=(0, 1, 2)), ranking(pages=(1, 0, 2)))
        self.assertEqual(fused["retrieved_pages"][:2], [0, 1])

    def test_duplicate_pages_fail(self):
        row = ranking(pages=(0, 0, 2))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_ranking(row)

    def test_population_alignment_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "sample or document mismatch"):
            fuse_rankings(ranking(sample="a"), ranking(sample="b"))

    def test_page_index_validity(self):
        with self.assertRaisesRegex(ValueError, "Invalid page_idx"):
            validate_ranking(ranking(pages=(0, 1, 3)))

    def test_full_page_coverage_required(self):
        row = ranking(); row["page_count"] = 4
        with self.assertRaisesRegex(ValueError, "depth"):
            validate_ranking(row)

    def test_rescue_regression_classification(self):
        row = {"audited_gold_pages": [1], "retrieved_pages": [1, 2, 3]}
        self.assertTrue(is_hit(row)); self.assertTrue(is_all_evidence(row))

    def test_union_diagnostic(self):
        bge = [{"audited_gold_pages": [1, 2], "retrieved_pages": [1, 9, 8]}]
        col = [{"audited_gold_pages": [1, 2], "retrieved_pages": [2, 7, 6]}]
        result = union_diagnostic(bge, col)
        self.assertEqual(result["metrics"]["union_hit@1"], 1.0)
        self.assertEqual(result["metrics"]["union_all_evidence@1"], 1.0)

    def test_all_evidence_metric(self):
        metrics = retrieval_metrics([{"audited_gold_pages": [1, 2], "retrieved_pages": [1, 2, 3]}])
        self.assertEqual(metrics["all_evidence_recall@1"], 0.0)
        self.assertEqual(metrics["all_evidence_recall@3"], 1.0)

    def test_mrr_uses_frozen_top5_cutoff(self):
        metrics = retrieval_metrics([{"audited_gold_pages": [6], "retrieved_pages": [0, 1, 2, 3, 4, 6]}])
        self.assertEqual(metrics["mrr"], 0.0)
        self.assertEqual(metrics["mrr_cutoff"], 5)

    def test_fixed_rrf_configuration_in_output(self):
        fused = fuse_rankings(ranking(), ranking())
        self.assertEqual((fused["rrf_k"], fused["weight_bge"], fused["weight_colpali"]), (60, 1.0, 1.0))

    def test_frozen_ids_and_correction_registry_align(self):
        registry = json.loads(CORRECTION_REGISTRY.read_text(encoding="utf-8"))
        eligible = [sid for sid, audit in registry["samples"].items() if audit.get("include_in_retrieval_metrics") and audit.get("resolved_pages")]
        b0 = read_jsonl(B0_RETRIEVAL)
        b1 = {row["sample_id"]: row for row in read_jsonl(B1_RETRIEVAL)}
        self.assertEqual([row["sample_id"] for row in b0], eligible)
        self.assertTrue(set(eligible) <= set(b1))
        for row in b0:
            audit = registry["samples"][row["sample_id"]]
            self.assertEqual(row["raw_gold_pages"], audit["raw_pages"])
            self.assertEqual(row["audited_gold_pages"], audit["resolved_pages"])


if __name__ == "__main__":
    unittest.main()
