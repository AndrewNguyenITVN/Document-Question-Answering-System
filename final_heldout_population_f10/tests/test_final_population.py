from __future__ import annotations

import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from f10.config import EXPECTED_QA_SHA256, SAMPLES  # noqa: E402
from f10.io_utils import canonical_json_sha, sha256  # noqa: E402


class FinalPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.population_path = ROOT / "outputs" / "final_heldout_population.json"
        cls.population = json.loads(cls.population_path.read_text(encoding="utf-8"))
        cls.documents = json.loads(
            (ROOT / "outputs" / "final_heldout_document_list.json").read_text(encoding="utf-8")
        )
        cls.exclusions = json.loads(
            (ROOT / "outputs" / "final_heldout_exclusions.json").read_text(encoding="utf-8")
        )
        cls.reserve = json.loads(
            (ROOT / "outputs" / "final_heldout_reserve.json").read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "audit" / "final_heldout_page_corrections.json").read_text(encoding="utf-8")
        )
        cls.exposure = json.loads(
            (ROOT / "audit" / "exposed_document_registry.json").read_text(encoding="utf-8")
        )
        cls.plan = json.loads(
            (ROOT / "outputs" / "final_candidate_plan.json").read_text(encoding="utf-8")
        )
        cls.config = json.loads(
            (ROOT / "preregistered_population_config.json").read_text(encoding="utf-8")
        )
        cls.manifest = json.loads(
            (ROOT / "outputs" / "final_heldout_manifest.json").read_text(encoding="utf-8")
        )
        cls.acceptance = json.loads(
            (ROOT / "outputs" / "f10_acceptance_verification.json").read_text(encoding="utf-8")
        )
        cls.audit_by_id = {row["sample_id"]: row for row in cls.audit["records"]}

    def test_32_population_target(self):
        self.assertEqual(len(self.population), 150)

    def test_33_answerable_only(self):
        forbidden = {"not answerable", "unanswerable", "n/a", ""}
        self.assertFalse(any(str(row["answer"]).strip().lower() in forbidden for row in self.population))

    def test_34_document_count(self):
        self.assertEqual(len(self.documents), 30)
        self.assertGreaterEqual(len(self.documents), 25)

    def test_35_document_list_matches_population(self):
        self.assertEqual(self.documents, sorted({row["doc_id"] for row in self.population}))

    def test_36_zero_exposed_document_overlap(self):
        exposed = {row["doc_id"] for row in self.exposure["records"]}
        self.assertFalse(set(self.documents) & exposed)

    def test_37_zero_prior_sample_overlap(self):
        self.assertFalse({row["sample_id"] for row in self.population} & set(self.exposure["exposed_sample_ids"]))

    def test_38_per_document_cap(self):
        counts = Counter(row["doc_id"] for row in self.population)
        self.assertLessEqual(max(counts.values()), self.config["qa_per_document_cap"])

    def test_39_deterministic_seed(self):
        self.assertEqual(self.config["seed"], 20260829)
        self.assertEqual(self.plan["seed"], self.config["seed"])

    def test_40_reserve_order_is_deterministic_suffix(self):
        used_replacements = {row["replacement_sample_id"] for row in self.exclusions["replacements"]}
        original = [row["sample_id"] for row in self.plan["reserve"]]
        remaining = [row["sample_id"] for row in self.reserve]
        self.assertEqual(original[: len(used_replacements)], ["mmlb-0006-9dac9dbae9"])
        self.assertEqual(original[len(used_replacements) :], remaining)

    def test_41_every_included_qa_has_audit(self):
        self.assertTrue(all(row["sample_id"] in self.audit_by_id for row in self.population))

    def test_42_every_included_audit_is_marked_final(self):
        self.assertTrue(all(self.audit_by_id[row["sample_id"]]["included_final"] for row in self.population))

    def test_43_gold_pages_valid_zero_based(self):
        for row in self.population:
            audit = self.audit_by_id[row["sample_id"]]
            self.assertTrue(row["audited_evidence_pages"])
            self.assertTrue(all(isinstance(page, int) and 0 <= page < audit["pdf_page_count"] for page in row["audited_evidence_pages"]))

    def test_44_no_ambiguous_or_invalid_included(self):
        excluded = {"AMBIGUOUS", "INVALID_DOCUMENT_MISMATCH", "MISSING_EVIDENCE", "OTHER_EXCLUDED"}
        self.assertFalse(any(self.audit_by_id[row["sample_id"]]["status"] in excluded for row in self.population))

    def test_45_overlay_preserves_raw_pages(self):
        for row in self.population:
            self.assertEqual(row["raw_evidence_pages"], self.audit_by_id[row["sample_id"]]["raw_evidence_pages"])

    def test_46_exclusions_persisted(self):
        self.assertEqual(len(self.exclusions["records"]), 1)
        self.assertEqual(self.exclusions["records"][0]["status"], "OTHER_EXCLUDED")

    def test_47_replacements_persisted(self):
        self.assertEqual(self.exclusions["replacements"], [{"replacement_for": "mmlb-0245-b0aed58fe9", "replacement_sample_id": "mmlb-0006-9dac9dbae9"}])

    def test_48_no_global_subtract_one(self):
        self.assertFalse(self.audit["global_page_transform_applied"])
        self.assertIn("UNCHANGED", {row["status"] for row in self.audit["records"]})
        self.assertIn("CORRECTED_MIXED_CONVENTION", {row["status"] for row in self.audit["records"]})

    def test_49_no_retrieval_or_text_sampling(self):
        self.assertFalse(self.config["retrieval_outputs_used"])
        self.assertFalse(self.config["text_available_used"])
        self.assertFalse(self.config["category_optimization"])

    def test_50_prohibited_executions_false(self):
        record = self.manifest["anti_leakage_execution_record"]
        self.assertTrue(all(value is False for value in record.values()))

    def test_51_population_hash_reproducible(self):
        expected = self.manifest["artifact_sha256"]["outputs/final_heldout_population.json"]
        self.assertEqual(sha256(self.population_path), expected)

    def test_52_audit_registry_hash_reproducible(self):
        basis = {key: value for key, value in self.audit.items() if key != "audit_canonical_sha256"}
        self.assertEqual(canonical_json_sha(basis), self.audit["audit_canonical_sha256"])

    def test_53_manifest_complete_and_canonical(self):
        required = {"protocol", "dataset", "exposure_registry", "eligible_pool", "selection", "population", "audit", "overlap_verification", "artifact_sha256"}
        self.assertTrue(required <= set(self.manifest))
        basis = {key: value for key, value in self.manifest.items() if key != "manifest_canonical_sha256"}
        self.assertEqual(canonical_json_sha(basis), self.manifest["manifest_canonical_sha256"])

    def test_54_json_artifacts_parse(self):
        for path in list((ROOT / "outputs").glob("*.json")) + list((ROOT / "audit").glob("*.json")):
            json.loads(path.read_text(encoding="utf-8"))

    def test_55_dataset_unchanged(self):
        self.assertEqual(sha256(SAMPLES), EXPECTED_QA_SHA256)

    def test_56_previous_milestones_immutable(self):
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "0a71742", "--"],
            cwd=REPO,
            text=True,
            encoding="utf-8",
        ).splitlines()
        self.assertTrue(all(path.startswith("final_heldout_population_f10/") for path in changed))

    def test_57_acceptance_checks_pass(self):
        self.assertTrue(self.acceptance["passed"])
        self.assertTrue(all(self.acceptance["checks"].values()))

    def test_58_exact_final_decision(self):
        self.assertEqual(self.manifest["decision"], "FINAL_HELDOUT_POPULATION_FROZEN")
        self.assertEqual(self.acceptance["decision"], "FINAL_HELDOUT_POPULATION_FROZEN")

    def test_59_no_final_retrieval_artifacts(self):
        allowed = {
            "f10_acceptance_verification.json",
            "final_candidate_plan.json",
            "final_heldout_document_list.json",
            "final_heldout_exclusions.json",
            "final_heldout_manifest.json",
            "final_heldout_population.json",
            "final_heldout_reserve.json",
        }
        self.assertEqual({path.name for path in (ROOT / "outputs").glob("*") if path.is_file()}, allowed)
        prohibited_keys = {"retrieved_pages", "retrieval_scores", "prediction", "text_available", "s3_branch"}
        self.assertFalse(any(prohibited_keys & set(row) for row in self.population))


if __name__ == "__main__":
    unittest.main()
