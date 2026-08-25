from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import torch

from b0_bge.bge_runtime import aggregate_max_page_scores, load_document_cache
from b0_bge.comparison import _classify
from b0_bge.io_utils import safe_doc_id, write_json, write_jsonl
from b0_bge.metrics import retrieval_metrics
from b0_bge.population import load_audited_population
from b0_bge.text_index import chunk_alignment_sha256, chunk_pages


class TinyTokenizer:
    def num_special_tokens_to_add(self, pair=False):
        return 2

    def encode(self, text, add_special_tokens=False):
        ids = [int(x) for x in text.split()]
        return [0, *ids, 2] if add_special_tokens else ids

    def decode(self, ids, skip_special_tokens=True):
        return " ".join(str(x) for x in ids)


class ExpandingRoundTripTokenizer(TinyTokenizer):
    def decode(self, ids, skip_special_tokens=True):
        return super().decode(ids, skip_special_tokens) + " 99"


class B0Tests(unittest.TestCase):
    def test_page_aware_chunking_never_crosses_pages(self):
        pages = [{"doc_id": "d.pdf", "page_idx": 0, "text": "1 2 3 4 5 6"}, {"doc_id": "d.pdf", "page_idx": 1, "text": "7 8 9"}]
        chunks = chunk_pages(pages, TinyTokenizer(), chunk_size=6, chunk_overlap=1)
        self.assertEqual({c["page_idx"] for c in chunks}, {0, 1})
        self.assertTrue(all(c["token_count"] <= 6 for c in chunks))
        self.assertTrue(all(not ("6" in c["text"] and "7" in c["text"]) for c in chunks))

    def test_overlap_stays_inside_page(self):
        chunks = chunk_pages([{"doc_id": "d.pdf", "page_idx": 2, "text": "1 2 3 4 5 6 7 8"}], TinyTokenizer(), 6, 1)
        self.assertEqual(chunks[0]["content_token_end"] - chunks[1]["content_token_start"], 1)

    def test_round_trip_expansion_is_shrunk_to_budget(self):
        chunks = chunk_pages(
            [{"doc_id": "d.pdf", "page_idx": 0, "text": "1 2 3 4 5 6 7 8"}],
            ExpandingRoundTripTokenizer(), 6, 1,
        )
        self.assertTrue(all(chunk["token_count"] <= 6 for chunk in chunks))
        self.assertTrue(all(
            first["content_token_end"] - second["content_token_start"] == 1
            for first, second in zip(chunks, chunks[1:])
        ))

    def test_max_page_aggregation(self):
        chunks = [{"page_idx": 2, "chunk_idx": 0, "text": "a"}, {"page_idx": 2, "chunk_idx": 1, "text": "b"}, {"page_idx": 3, "chunk_idx": 0, "text": "c"}]
        ranked = aggregate_max_page_scores(torch.tensor([0.2, 0.8, 0.7]), chunks)
        self.assertEqual([r["page_idx"] for r in ranked], [2, 3])
        self.assertAlmostEqual(ranked[0]["page_score"], 0.8, places=6)

    def test_closed_document_cache_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); doc_id = "a.pdf"; target = root / "bge" / safe_doc_id(doc_id); target.mkdir(parents=True)
            chunks = [{"chunk_id": "x", "doc_id": "other.pdf", "page_idx": 0, "chunk_idx": 0, "text": "x"}]
            torch.save(torch.ones((1, 2)), target / "embeddings.pt"); write_jsonl(target / "chunks.jsonl", chunks)
            write_json(target / "metadata.json", {"doc_id": doc_id, "chunk_alignment_sha256": chunk_alignment_sha256(chunks)})
            with self.assertRaisesRegex(ValueError, "Closed-document"):
                load_document_cache(root, doc_id, {"doc_id": doc_id})

    def test_embedding_chunk_alignment_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); doc_id = "a.pdf"; target = root / "bge" / safe_doc_id(doc_id); target.mkdir(parents=True)
            chunks = [{"chunk_id": "x", "doc_id": doc_id, "page_idx": 0, "chunk_idx": 0, "text": "x"}]
            torch.save(torch.ones((2, 2)), target / "embeddings.pt"); write_jsonl(target / "chunks.jsonl", chunks)
            write_json(target / "metadata.json", {"doc_id": doc_id, "chunk_alignment_sha256": chunk_alignment_sha256(chunks)})
            with self.assertRaisesRegex(ValueError, "length mismatch"):
                load_document_cache(root, doc_id, {"doc_id": doc_id})

    def test_metric_correctness(self):
        rows = [{"audited_gold_pages": [1, 2], "retrieved_pages": [2, 3, 1]}]
        metrics = retrieval_metrics(rows)
        self.assertEqual(metrics["hit@1"], 1.0); self.assertEqual(metrics["recall@1"], 0.5)
        self.assertEqual(metrics["all_evidence_recall@3"], 1.0); self.assertEqual(metrics["mrr"], 1.0)

    def test_complementarity_classification(self):
        self.assertEqual(_classify({2}, [2, 9], [3, 4], 3), (True, False))
        self.assertEqual(_classify({2, 3}, [2, 3], [2, 8], 3, all_evidence=True), (True, False))

    def test_population_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); registry = root / "registry.json"; b1 = root / "b1.jsonl"
            write_json(registry, {"samples": {}}); write_jsonl(b1, [])
            with self.assertRaisesRegex(ValueError, "exactly 37"):
                load_audited_population(registry, b1)

    def test_chunk_ids_are_stable(self):
        pages = [{"doc_id": "d.pdf", "page_idx": 0, "text": "1 2 3 4 5 6"}]
        first = chunk_pages(pages, TinyTokenizer(), 6, 1); second = chunk_pages(pages, TinyTokenizer(), 6, 1)
        self.assertEqual([x["chunk_id"] for x in first], [x["chunk_id"] for x in second])
        self.assertEqual(chunk_alignment_sha256(first), chunk_alignment_sha256(second))

    def test_zero_based_page_indices_retained(self):
        pages = [{"doc_id": "d.pdf", "page_idx": 0, "text": "1 2"}]
        self.assertEqual(chunk_pages(pages, TinyTokenizer(), 6, 1)[0]["page_idx"], 0)


if __name__ == "__main__":
    unittest.main()
