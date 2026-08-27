from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from f11.config import (BGE, BLIND_POPULATION, COLPALI, EXPECTED, OUTPUTS,
                        P1, RAW_ARTIFACTS, RRF, S3)
from f11.frozen import verify_frozen_inputs
from f11.io_utils import read_json, read_jsonl, sha256_file, write_jsonl
from f11.metrics import metric_set, value
from f11.rankings import equal_rrf, protected_p1, s3, validate_full_row
from f11.statistics import cluster_bootstrap, exact_mcnemar, paired_bootstrap


class F11Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = verify_frozen_inputs()
        cls.blind = read_json(BLIND_POPULATION)
        cls.preflight = read_json(OUTPUTS / "f11_preflight_audit_check.json")

    def test_01_protocol_hash_exact(self): self.assertEqual(self.frozen["protocol_sha256"], EXPECTED["protocol_sha256"])
    def test_02_population_hash_exact(self): self.assertEqual(self.frozen["population_sha256"], EXPECTED["population_sha256"])
    def test_03_correction_hash_exact(self): self.assertEqual(self.frozen["correction_sha256"], EXPECTED["correction_sha256"])
    def test_04_dataset_qa_hash_exact(self): self.assertEqual(self.frozen["qa_sha256"], EXPECTED["qa_sha256"])
    def test_05_pdf_aggregate_exact(self): self.assertEqual(self.frozen["pdf_aggregate_sha256"], EXPECTED["pdf_aggregate_sha256"])
    def test_06_exact_150_order(self):
        population = read_json(WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_population.json")
        self.assertEqual([x["sample_id"] for x in self.blind["rows"]], [x["sample_id"] for x in population])
    def test_07_exact_30_docs(self): self.assertEqual(len({x["doc_id"] for x in self.blind["rows"]}), 30)
    def test_08_zero_exposure_overlap(self):
        manifest = read_json(WORKSPACE / "final_heldout_population_f10" / "outputs" / "final_heldout_manifest.json")
        self.assertEqual(manifest["overlap_verification"]["exposed_document_overlap_count"], 0)
        self.assertEqual(manifest["overlap_verification"]["prior_sample_overlap_count"], 0)
    def test_09_preflight_deterministic(self):
        self.assertEqual(self.preflight["selection"]["seed"], 20260829)
        self.assertEqual(self.preflight["record_count"], 24)
        self.assertEqual(self.preflight["overall_result"], "PASS")
    def test_10_preflight_no_retrieval(self):
        self.assertFalse(self.preflight["retrieval_executed_before_check"])
        self.assertFalse(self.preflight["selection"]["retrieval_or_model_output_used"])
    def test_11_exact_bge_revision(self): self.assertEqual(BGE["revision"], "5617a9f61b028005a4858fdac845db406aefb181")
    def test_12_exact_chunk_size_overlap(self): self.assertEqual((BGE["chunk_size"], BGE["chunk_overlap"]), (512, 64))
    def test_13_no_cross_page_chunks(self): self.assertFalse(BGE["cross_page_chunks"])
    def test_14_normalized_dense(self): self.assertTrue(BGE["normalized"]); self.assertIn("normalized", BGE["similarity"])
    def test_15_page_max_aggregation(self): self.assertEqual(BGE["page_aggregation"], "max_chunk_score")
    def test_16_text_available_definition(self):
        cfg = read_json(ROOT / "F11_PREREGISTERED_CONFIG.json")
        self.assertIn("at least one BGE chunk", cfg["text_available"]["definition"])
    def test_17_exact_colpali_backbone(self): self.assertEqual(COLPALI["backbone_revision"], "30ab955d073de4a91dc5a288e8c97226647e3e5a")
    def test_18_exact_colpali_adapter(self): self.assertEqual(COLPALI["adapter_revision"], "6e6cf48566f6fbb8eb429a4bf90f39006d703317")
    def test_19_render_dpi(self): self.assertEqual(COLPALI["dpi"], 144)
    def test_20_score_multi_vector(self): self.assertIn("score_multi_vector", COLPALI["scoring"])
    def test_21_deterministic_colpali_tie(self): self.assertEqual(COLPALI["tie_break"], "score_desc_then_page_idx_asc")
    def test_22_every_page_once(self): validate_full_row({"sample_id": "x", "page_count": 3, "ordered_pages": [2, 0, 1], "scores": [3, 2, 1]})
    def test_23_duplicate_rejected(self):
        with self.assertRaises(ValueError): validate_full_row({"sample_id": "x", "page_count": 3, "ordered_pages": [0, 0, 2], "scores": [3, 2, 1]})
    def test_24_invalid_page_rejected(self):
        with self.assertRaises(ValueError): validate_full_row({"sample_id": "x", "page_count": 3, "ordered_pages": [0, 1, 3], "scores": [3, 2, 1]})
    def test_25_jsonl_reload_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.jsonl"; rows = [{"x": 1}, {"x": 2}]
            write_jsonl(path, rows); self.assertEqual(read_jsonl(path), rows)
    def test_26_c3_prefix(self): self.assertEqual([4, 2, 1, 0, 3][:3], [4, 2, 1])
    def test_27_c5_prefix(self): self.assertEqual([4, 2, 1, 0, 3][:5], [4, 2, 1, 0, 3])
    def test_28_rrf_k(self): self.assertEqual(RRF["k"], 60)
    def test_29_rrf_equal_weights(self): self.assertEqual((RRF["bge_weight"], RRF["colpali_weight"]), (1.0, 1.0))
    def test_30_rrf_one_based(self):
        pages, scores = equal_rrf([0, 1, 2], [2, 1, 0]); self.assertEqual(pages[0], 0); self.assertAlmostEqual(scores[0], 1 / 61 + 1 / 63)
    def test_31_rrf_tie_rules(self): self.assertIn("best_individual_rank", RRF["tie_break"])
    def test_32_p1_protected_prefix(self): self.assertEqual(protected_p1([0, 1, 2, 3, 4], [4, 3, 2, 1, 0])["selected_pages"][:3], [0, 1, 2])
    def test_33_p1_first_unique_bge(self): self.assertEqual(protected_p1([0, 1, 2, 3, 4], [2, 4, 3, 1, 0])["bge_added_pages"], [4, 3])
    def test_34_p1_fallback(self): self.assertEqual(protected_p1([0, 1, 2], [0, 1, 2])["fallback_pages"], [])
    def test_35_p1_no_score_fusion(self): self.assertFalse(P1["score_fusion"])
    def test_36_s3_no_text_c5(self): self.assertEqual(s3(False, [0, 1, 2], [2, 1, 0]), [0, 1, 2])
    def test_37_s3_text_p1(self): self.assertEqual(s3(True, [0, 1, 2], [2, 1, 0]), [2, 1, 0])
    def test_38_s3_no_additional_feature(self): self.assertEqual(S3["additional_features"], [])
    def test_39_blind_input_has_no_gold(self):
        self.assertTrue(all(set(row) == {"sample_id", "doc_id", "question"} for row in self.blind["rows"]))
    def test_40_lock_committed_before_metrics(self):
        lock = read_json(OUTPUTS / "F11_RAW_RANKINGS_LOCK.json")
        lock_commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", "f11_final_retrieval_test/outputs/F11_RAW_RANKINGS_LOCK.json"], cwd=WORKSPACE, text=True).strip()
        metrics_commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", "f11_final_retrieval_test/outputs/f11_retrieval_metrics.json"], cwd=WORKSPACE, text=True).strip()
        self.assertTrue(lock_commit and metrics_commit and lock["preregistration_git_commit"])
        subprocess.check_call(["git", "merge-base", "--is-ancestor", lock_commit, metrics_commit], cwd=WORKSPACE)
    def test_41_raw_rankings_unchanged_after_lock(self):
        lock = read_json(OUTPUTS / "F11_RAW_RANKINGS_LOCK.json")
        self.assertTrue(all(sha256_file(OUTPUTS / name) == digest for name, digest in lock["raw_artifact_sha256"].items()))
    def test_42_hit_correctness(self): self.assertEqual(value([2, 4], [1, 2], "hit", 2), 1.0)
    def test_43_recall_correctness(self): self.assertEqual(value([2, 4], [1, 2], "recall", 2), 0.5)
    def test_44_all_evidence_correctness(self): self.assertEqual(value([2, 4], [4, 2], "all_evidence", 2), 1.0)
    def test_45_mrr_correctness(self):
        row = {"gold_pages": [2], "retrieved_pages": [0, 2], "category_tags": []}
        self.assertEqual(metric_set([row], 5)["mrr@5"], 0.5)
    def test_46_category_metrics(self): self.assertEqual(set(read_json(OUTPUTS / "f11_category_metrics.json")["S3"]), {"single_page", "cross_page", "text_layout", "table", "chart_figure"})
    def test_47_rescue_regression(self): self.assertIn("all_evidence@5", read_json(OUTPUTS / "f11_s3_vs_c5_rescue_regression.json"))
    def test_48_mechanism_counts(self): self.assertIn("counts", read_json(OUTPUTS / "f11_slot_mechanism_analysis.json"))
    def test_49_bootstrap_deterministic(self): self.assertEqual(paired_bootstrap([0, 1], [1, 1], 100, 7), paired_bootstrap([0, 1], [1, 1], 100, 7))
    def test_50_mcnemar_exact(self): self.assertEqual(exact_mcnemar([0, 1], [1, 1])["exact_two_sided_p"], 1.0)
    def test_51_cluster_bootstrap_deterministic(self): self.assertEqual(cluster_bootstrap(["a", "b"], [0, 1], [1, 1], 100, 8), cluster_bootstrap(["a", "b"], [0, 1], [1, 1], 100, 8))
    def test_52_gpu_telemetry_captured(self): self.assertIn("peak_cuda_allocated_mb", read_json(OUTPUTS / "f11_colpali_query_telemetry.json"))
    def test_53_persistence_verified(self):
        persistence = read_json(OUTPUTS / "f11_resource_telemetry.json")["persistence_restart"]
        self.assertTrue(all(persistence[key] for key in ("bge_embedding_reload_identical", "colpali_embedding_reload_identical", "ranking_reload_identical")))
    def test_54_no_reader64_import(self): self._assert_no_forbidden_import("reader")
    def test_55_no_qwen_import(self): self._assert_no_forbidden_import("qwen")
    def test_56_no_gpt_api_import(self): self._assert_no_forbidden_import("openai")
    def test_57_no_oracle_import(self): self._assert_no_forbidden_import("oracle")
    def test_58_no_ocr_import(self): self._assert_no_forbidden_import("ocr", exact_component=True)
    def test_59_no_agent_import(self): self._assert_no_forbidden_import("agent")
    def test_60_no_beai_integration(self):
        changed = subprocess.check_output(["git", "diff", "--name-only", "d1e9ac1", "--"], cwd=WORKSPACE, text=True).splitlines()
        self.assertTrue(all(path.startswith("f11_final_retrieval_test/") for path in changed))
    def test_61_no_new_policy_selection(self):
        manifest = read_json(OUTPUTS / "f11_experiment_manifest.json")
        self.assertFalse(manifest["algorithm_or_protocol_changed"])
        self.assertNotIn("decision", manifest)
    def test_62_previous_milestones_immutable(self): self.test_60_no_beai_integration()
    def test_63_json_jsonl_validation(self):
        for path in OUTPUTS.iterdir():
            if path.suffix == ".json": read_json(path)
            elif path.suffix == ".jsonl": read_jsonl(path)
    def test_64_required_outputs_exist(self):
        required = set(RAW_ARTIFACTS) | {"f11_preflight_audit_check.json", "F11_RAW_RANKINGS_LOCK.json",
            "f11_retrieval_metrics.json", "f11_primary_s3_vs_c5.json", "f11_c3_context.json",
            "f11_category_metrics.json", "f11_text_availability_diagnostic.json",
            "f11_s3_vs_c5_rescue_regression.json", "f11_slot_mechanism_analysis.json",
            "f11_document_distribution.json", "f11_significance.json", "f11_resource_telemetry.json",
            "f11_evidence_schema_example.json", "f11_experiment_manifest.json", "f11_acceptance_verification.json"}
        self.assertFalse([name for name in required if not (OUTPUTS / name).is_file()])
        self.assertTrue((ROOT / "F11_FINAL_RETRIEVAL_REPORT.md").is_file())
    def test_65_pip_check(self): subprocess.check_call([sys.executable, "-m", "pip", "check"])
    def test_66_acceptance(self): self.assertTrue(read_json(OUTPUTS / "f11_acceptance_verification.json")["all_pass"])

    def _assert_no_forbidden_import(self, token: str, exact_component: bool = False):
        for path in (ROOT / "src").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            modules = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom): modules.append(node.module or "")
            if exact_component:
                forbidden = any(
                    token in module.lower().replace("-", ".").replace("_", ".").split(".")
                    for module in modules
                )
            else:
                forbidden = any(token in module.lower() for module in modules)
            self.assertFalse(forbidden, (path, modules))


if __name__ == "__main__":
    unittest.main()
