from __future__ import annotations

import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from v21.config import (BGE_RANKINGS, COLPALI_RANKINGS, CONFIG_PATH, OUTPUTS, POPULATION, REGISTRY, ROOT as PROJECT_ROOT,
                        TEXT_DIAGNOSTIC, V20_RANKINGS)
from v21.io_utils import read_jsonl, sha256


class FrozenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["frozen_inputs"]

    def test_hashes(self):
        mapping = {"validation_population_sha256": POPULATION, "correction_registry_sha256": REGISTRY,
            "bge_full_ranking_sha256": BGE_RANKINGS, "colpali_full_ranking_sha256": COLPALI_RANKINGS,
            "text_availability_diagnostic_sha256": TEXT_DIAGNOSTIC, "v20_protected_ranking_sha256": V20_RANKINGS}
        for name, path in mapping.items(): self.assertEqual(sha256(path), self.cfg[name])

    def test_same_150_ids_order(self):
        pop = json.loads(POPULATION.read_text(encoding="utf-8")); expected = [r["sample_id"] for r in pop]
        self.assertEqual(len(expected), len(set(expected)))
        self.assertEqual(len(expected), 150)
        self.assertEqual([r["sample_id"] for r in read_jsonl(COLPALI_RANKINGS)], expected)
        self.assertEqual([r["sample_id"] for r in read_jsonl(BGE_RANKINGS)], expected)

    def test_no_model_gpu_api_imports(self):
        forbidden = {"torch", "transformers", "openai", "requests", "FlagEmbedding", "colpali_engine"}; imports = set()
        for path in (PROJECT_ROOT / "src").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): imports.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module: imports.add(node.module.split(".")[0])
        self.assertFalse(imports & forbidden)


@unittest.skipUnless((OUTPUTS / "v21_group_folds.json").exists(), "prepare not run")
class PreparedTests(unittest.TestCase):
    def test_features_have_only_frozen_names(self):
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8")); rows = read_jsonl(OUTPUTS / "v21_features.jsonl")
        self.assertEqual(len(rows), 150)
        for row in rows: self.assertEqual(list(row["features"]), cfg["features"])

    def test_group_folds_have_no_doc_overlap_and_exact_oof_coverage(self):
        artifact = json.loads((OUTPUTS / "v21_group_folds.json").read_text(encoding="utf-8")); seen = []
        for fold in artifact["folds"]:
            self.assertFalse(set(fold["train_document_ids"]) & set(fold["test_document_ids"]))
            seen.extend(fold["test_sample_ids"])
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(len(seen), 150)

    def test_score_availability_true(self):
        value = json.loads((OUTPUTS / "v21_feature_availability.json").read_text(encoding="utf-8"))
        self.assertTrue(value["score_features_available"])
        self.assertFalse(value["gold_evidence_read_for_decision"])


if __name__ == "__main__": unittest.main()
