from __future__ import annotations

import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path

from validation_population.config import (AUDIT_ROOT, OUTPUTS_ROOT, PDF_ROOT,
                                          PILOT_DOCS, PILOT_POPULATION,
                                          QA_PER_DOCUMENT_CAP, SAMPLES_PATH, SEED)
from validation_population.dataset import category_tags, load_samples
from validation_population.freeze import (ACCEPTANCE_PATH, DISJOINT_PATH,
                                           EXPECTED_QA_SHA256, MANIFEST_PATH,
                                           POPULATION_PATH, REGISTRY_PATH,
                                           STATISTICS_PATH, sha256)


class FrozenPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.population = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.disjoint = json.loads(DISJOINT_PATH.read_text(encoding="utf-8"))
        cls.stats = json.loads(STATISTICS_PATH.read_text(encoding="utf-8"))

    def test_01_pilot_documents_excluded(self): self.assertFalse({r["doc_id"] for r in self.population} & PILOT_DOCS)
    def test_02_pilot_sample_ids_excluded(self): self.assertEqual(self.disjoint["pilot_sample_overlap"], 0)
    def test_03_seed(self): self.assertEqual(self.manifest["sampling_seed"], SEED)
    def test_04_exactly_150(self): self.assertEqual(len(self.population), 150)
    def test_05_document_diversity(self): self.assertGreaterEqual(len({r["doc_id"] for r in self.population}), 20)
    def test_06_answerable_only(self): self.assertTrue(all(r["answer"].strip().lower() != "not answerable" for r in self.population))
    def test_07_document_cap(self): self.assertLessEqual(max(Counter(r["doc_id"] for r in self.population).values()), QA_PER_DOCUMENT_CAP)
    def test_08_raw_preserved(self):
        source = {s.sample_id: s.raw_evidence_pages for s in load_samples(SAMPLES_PATH)}
        self.assertTrue(all(r["raw_evidence_pages"] == source[r["sample_id"]] for r in self.population))
    def test_09_overlay_works(self): self.assertTrue(any(r["raw_evidence_pages"] != r["audited_evidence_pages"] for r in self.population))
    def test_10_no_global_shift(self):
        self.assertFalse(self.registry["global_page_transform_applied"])
        self.assertTrue(any(r["status"] == "unchanged" for r in self.registry["records"]))
        self.assertTrue(any(r["status"] == "corrected" for r in self.registry["records"]))
    def test_11_bounds(self): self.assertTrue(all(all(0 <= p < r["pdf_page_count"] for p in r["audited_evidence_pages"]) for r in self.population))
    def test_12_ambiguous_excluded(self):
        bad = {r["sample_id"] for r in self.registry["records"] if r["status"] in {"ambiguous", "invalid_missing", "excluded"}}
        self.assertFalse(bad & {r["sample_id"] for r in self.population})
    def test_13_dataset_unchanged(self): self.assertEqual(sha256(SAMPLES_PATH), EXPECTED_QA_SHA256)
    def test_14_final_order(self): self.assertEqual([r["sample_id"] for r in self.population], self.manifest["final_population_ids"])
    def test_15_category_extraction(self):
        sample = next(s for s in load_samples(SAMPLES_PATH) if s.sample_id == self.population[0]["sample_id"])
        self.assertEqual(sorted(category_tags(sample)), self.population[0]["category_tags"])
    def test_16_single_cross(self): self.assertTrue(all(r["single_or_cross_page"] == ("cross-page" if len(r["audited_evidence_pages"]) > 1 else "single-page") for r in self.population))
    def test_17_registry_hash(self): self.assertEqual(sha256(REGISTRY_PATH), self.manifest["correction_registry_sha256"])
    def test_18_manifest_hashes(self):
        root = OUTPUTS_ROOT.parent
        self.assertTrue(all(sha256(root / rel) == digest for rel, digest in self.manifest["artifact_sha256"].items()))
    def test_19_no_retrieval_artifact(self):
        prohibited = ("retrieval", "colpali", "bge", "rrf", "prediction")
        generated = [p.name.lower() for p in OUTPUTS_ROOT.iterdir() if p.is_file()]
        self.assertFalse([name for name in generated if any(token in name for token in prohibited)])
        self.assertEqual(self.manifest["retrieval_runs_performed"], 0)
    def test_20_fail_closed_invalid_record(self):
        reliable = {"unchanged", "corrected"}
        self.assertTrue(all(r["status"] in reliable and r["audited_evidence_pages"] for r in self.registry["records"] if r["sample_id"] in {x["sample_id"] for x in self.population}))
    def test_21_acceptance(self): self.assertTrue(json.loads(ACCEPTANCE_PATH.read_text(encoding="utf-8"))["all_pass"])


if __name__ == "__main__":
    unittest.main()
