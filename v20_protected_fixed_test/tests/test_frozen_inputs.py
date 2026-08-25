from __future__ import annotations

import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from v20.config import (BGE_RANKINGS, COLPALI_RANKINGS, CONFIG_PATH, POPULATION,
                        REGISTRY, ROOT as PROJECT_ROOT, TEXT_DIAGNOSTIC, V11_MANIFEST)
from v20.io_utils import read_jsonl, sha256


class FrozenInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["frozen_inputs"]

    def test_population_and_registry_hashes(self):
        self.assertEqual(sha256(POPULATION), self.cfg["validation_population_sha256"])
        self.assertEqual(sha256(REGISTRY), self.cfg["correction_registry_sha256"])

    def test_frozen_ranking_hashes(self):
        self.assertEqual(sha256(BGE_RANKINGS), self.cfg["bge_full_ranking_sha256"])
        self.assertEqual(sha256(COLPALI_RANKINGS), self.cfg["colpali_full_ranking_sha256"])
        self.assertEqual(sha256(V11_MANIFEST), self.cfg["v11_v12_manifest_sha256"])
        self.assertEqual(sha256(TEXT_DIAGNOSTIC), self.cfg["text_availability_diagnostic_sha256"])

    def test_same_150_ids_and_order(self):
        population = json.loads(POPULATION.read_text(encoding="utf-8"))
        bge, col = read_jsonl(BGE_RANKINGS), read_jsonl(COLPALI_RANKINGS)
        expected = [row["sample_id"] for row in population]
        self.assertEqual(len(expected), 150)
        self.assertEqual([row["sample_id"] for row in bge], expected)
        self.assertEqual([row["sample_id"] for row in col], expected)

    def test_canonical_full_closed_document_inputs(self):
        for rows in (read_jsonl(BGE_RANKINGS), read_jsonl(COLPALI_RANKINGS)):
            for row in rows:
                self.assertTrue(row["doc_id"])
                self.assertEqual(sorted(item["page_idx"] for item in row["ranking"]), list(range(row["page_count"])))

    def test_no_model_or_api_imports(self):
        forbidden = {"torch", "transformers", "openai", "FlagEmbedding", "colpali_engine", "requests"}
        imported = set()
        for path in (PROJECT_ROOT / "src").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module: imported.add(node.module.split(".")[0])
        self.assertFalse(imported & forbidden)


if __name__ == "__main__":
    unittest.main()
