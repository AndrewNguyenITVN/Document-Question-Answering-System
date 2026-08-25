from __future__ import annotations

import inspect
import json
import subprocess
import unittest

from b3_reader.analysis import category_metrics, classify_transition, in_category
from b3_reader.config import (
    B0_ROOT, B1_ROOT, B2_ROOT, CORRECTION_REGISTRY,
    DIRECT_CONTROL_MAX_NEW_TOKENS, FROZEN_ORACLE, FROZEN_ORACLE_METRICS,
    FROZEN_ORACLE_OPENAI, PROJECT_ROOT, SYNTHESIS_MAX_NEW_TOKENS, WORKSPACE_ROOT,
)
from b3_reader.evidence import (
    load_prompts, parse_evidence_json, render_extraction_prompt,
    render_synthesis_prompt, serialize_evidence_pool,
)
from b3_reader.io_utils import read_jsonl
from b3_reader.pipeline import validate_population
from b3_reader.reader import FrozenQwenReader, cuda_telemetry


class B3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = read_jsonl(FROZEN_ORACLE)
        cls.frozen_openai = read_jsonl(FROZEN_ORACLE_OPENAI)
        cls.registry = json.loads(CORRECTION_REGISTRY.read_text(encoding="utf-8"))
        cls.extraction_prompt, cls.synthesis_prompt = load_prompts()

    def test_01_same_37_oracle_population(self):
        validate_population(self.frozen)
        self.assertEqual(len(self.frozen), 37)

    def test_02_correction_registry_application(self):
        for row in self.frozen:
            self.assertEqual(row["audited_gold_pages"], self.registry["samples"][row["sample_id"]]["resolved_pages"])

    def test_03_gold_page_order(self):
        self.assertTrue(all(row["audited_gold_pages"] == sorted(row["audited_gold_pages"]) for row in self.frozen))

    def test_04_one_page_at_a_time_signature(self):
        parameters = inspect.signature(FrozenQwenReader.extract_page).parameters
        self.assertIn("image_path", parameters)
        self.assertNotIn("image_paths", parameters)

    def test_05_no_multi_image_extraction_call(self):
        source = inspect.getsource(FrozenQwenReader.extract_page)
        self.assertIn("[image]", source)
        self.assertNotIn("image_paths", source)

    def test_06_valid_json_parsing(self):
        raw = '{"page_idx": 7, "relevant": true, "evidence": [{"text": "25%", "relation_to_question": "female employees"}]}'
        self.assertTrue(parse_evidence_json(raw, 7)["relevant"])

    def test_07_markdown_fence_cleanup_is_deterministic(self):
        raw = '```json\n{"page_idx": 0, "relevant": false, "evidence": []}\n```'
        self.assertFalse(parse_evidence_json(raw, 0)["relevant"])

    def test_08_malformed_json_preserved_as_failure(self):
        with self.assertRaisesRegex(ValueError, "Malformed"):
            parse_evidence_json("not json", 0)

    def test_09_evidence_page_idx_integrity(self):
        with self.assertRaisesRegex(ValueError, "page_idx"):
            parse_evidence_json('{"page_idx": 2, "relevant": false, "evidence": []}', 1)

    def test_10_deterministic_evidence_serialization(self):
        pages = [{"page_idx": 2, "parse_success": True, "parsed": {"page_idx": 2, "relevant": True, "evidence": [{"text": "x", "relation_to_question": "y"}]}}]
        self.assertEqual(serialize_evidence_pool(pages), serialize_evidence_pool(pages))

    def test_11_synthesis_receives_no_image_input(self):
        source = inspect.getsource(FrozenQwenReader.synthesize_text)
        self.assertIn("None", source)
        self.assertNotIn("Image.open", source)

    def test_12_synthesis_receives_original_question(self):
        prompt = render_synthesis_prompt(self.synthesis_prompt, "ORIGINAL QUESTION", "Int", "- Page 0: x")
        self.assertIn("ORIGINAL QUESTION", prompt)

    def test_13_no_gold_answer_enters_reader_prompt(self):
        question, gold = "How many people?", "SECRET_GOLD_12"
        extraction = render_extraction_prompt(self.extraction_prompt, question, 0)
        synthesis = render_synthesis_prompt(self.synthesis_prompt, question, "Int", "- Page 0: visible evidence")
        self.assertNotIn(gold, extraction + synthesis)

    def test_14_direct_structured_final_budget_equality(self):
        self.assertEqual(DIRECT_CONTROL_MAX_NEW_TOKENS, SYNTHESIS_MAX_NEW_TOKENS)

    def test_15_rescue_regression_classification(self):
        self.assertEqual(classify_transition(0, 1), "rescue")
        self.assertEqual(classify_transition(1, 0), "regression")

    def test_16_category_breakdown(self):
        single = {"audited_gold_pages": [1], "evidence_sources": ["Table"]}
        cross = {"audited_gold_pages": [1, 2], "evidence_sources": ["Pure-text"]}
        self.assertTrue(in_category(single, "single_page")); self.assertTrue(in_category(single, "table"))
        self.assertTrue(in_category(cross, "cross_page")); self.assertTrue(in_category(cross, "text_layout"))

    def test_17_gpt4o_prediction_field_and_metric_consistency(self):
        computed = category_metrics(self.frozen_openai)
        frozen_metrics = json.loads(FROZEN_ORACLE_METRICS.read_text(encoding="utf-8"))["groups"]
        for group, frozen_key in (("overall", "all"), ("single_page", "single_page"), ("cross_page", "cross_page"), ("text_layout", "text_layout"), ("table", "table"), ("chart_figure", "chart_figure")):
            self.assertAlmostEqual(computed[group]["acc"], frozen_metrics[frozen_key]["acc"])
            self.assertAlmostEqual(computed[group]["f1"], frozen_metrics[frozen_key]["f1"])

    def test_18_cuda_telemetry_field_names(self):
        source = inspect.getsource(cuda_telemetry)
        self.assertIn("max_cuda_memory_allocated_mb", source)
        self.assertIn("max_cuda_memory_reserved_mb", source)

    def test_19_exact_prompt_schema_has_no_controller_fields(self):
        for forbidden in ("evidence_sufficient", "preferred_modality", "retrieve_more", "confidence", "next_query"):
            self.assertNotIn(forbidden, self.extraction_prompt)

    def test_20_previous_b0_b1_b2_artifacts_immutable(self):
        refs = (("c282026", B0_ROOT), ("7878642", B1_ROOT), ("8c02157", B2_ROOT))
        for commit, root in refs:
            relative = str(root.relative_to(WORKSPACE_ROOT))
            result = subprocess.run(["git", "diff", "--quiet", commit, "--", relative], cwd=WORKSPACE_ROOT)
            self.assertEqual(result.returncode, 0, relative)


if __name__ == "__main__":
    unittest.main()
