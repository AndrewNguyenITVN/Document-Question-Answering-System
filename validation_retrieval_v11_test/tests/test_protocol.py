from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyze import all_evidence, hit, metrics, partition
from common import load_population, sha256, POPULATION_PATH


class ProtocolTests(unittest.TestCase):
    def test_population(self): self.assertEqual(len(load_population()), 150)
    def test_unique_ids(self): self.assertEqual(len({x["sample_id"] for x in load_population()}), 150)
    def test_gold_nonempty(self): self.assertTrue(all(x["audited_evidence_pages"] for x in load_population()))
    def test_hash_stable(self): self.assertEqual(sha256(POPULATION_PATH), "60070ae8e70423bde8f377949e9de46c834b229a281f3a5a4f127aa3c6706781")
    def test_metrics(self):
        rows=[{"audited_gold_pages":[1],"retrieved_pages":[1,2,3]}]
        self.assertEqual(metrics(rows)["hit@1"],1.0); self.assertEqual(metrics(rows)["mrr@5"],1.0)
    def test_hit(self): self.assertTrue(hit({"audited_gold_pages":[2],"retrieved_pages":[1,2]},2))
    def test_all(self): self.assertFalse(all_evidence({"audited_gold_pages":[2,3],"retrieved_pages":[2,1]},2))
    def test_partition(self):
        a=[{"sample_id":"x","audited_gold_pages":[1],"retrieved_pages":[1]}]
        b=[{"sample_id":"x","audited_gold_pages":[1],"retrieved_pages":[2]}]
        self.assertEqual(partition(a,b,1)["bge_only_hit"]["count"],1)


if __name__ == "__main__": unittest.main()
