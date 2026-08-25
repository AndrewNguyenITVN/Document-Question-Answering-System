import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from b1_m3docrag.config import DATASET_ROOT, PAGES_ROOT
from b1_m3docrag.dataset import MMLongBenchDoc
from b1_m3docrag.metrics import retrieval_metrics
from b1_m3docrag.pages import load_page_metadata, page_image_path
from b1_m3docrag.answer_eval import score_answer
from b1_m3docrag.oracle import oracle_population
from b1_m3docrag.oracle_eval import compare_readers
from b1_m3docrag.openai_eval import OpenAIAnswerExtractor
from b1_m3docrag.io_utils import read_jsonl, write_jsonl


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = MMLongBenchDoc(DATASET_ROOT)

    def test_official_snapshot_loads(self):
        self.assertEqual(len(self.dataset.samples), 1091)
        self.assertEqual(len({s.doc_id for s in self.dataset.samples}), 135)

    def test_raw_annotation_zero_is_retained_for_audit(self):
        sample = next(s for s in self.dataset.samples if s.evidence_pages == [0])
        self.assertEqual(sample.evidence_pages, [0])

    def test_page_mapping_is_exact(self):
        doc_id = "e79deb02a0c0e87511080836c5d4347b.pdf"
        metadata = load_page_metadata(doc_id, PAGES_ROOT)
        for page in metadata["pages"]:
            self.assertEqual(
                page_image_path(doc_id, page["page_idx"], PAGES_ROOT).name,
                f"page_{page['page_idx']:04d}.png",
            )

    def test_hit_and_recall(self):
        rows = [{"gold_pages": [2, 4], "retrieved_pages": [4, 8, 2, 9, 7]}]
        metrics = retrieval_metrics(rows)
        self.assertEqual(metrics["hit@1"], 1.0)
        self.assertEqual(metrics["recall@1"], 0.5)
        self.assertEqual(metrics["recall@3"], 1.0)

    def test_audited_registry_covers_fixed_smoke_set(self):
        root = Path(__file__).resolve().parents[1]
        registry = json.loads((root / "audit" / "smoke50_page_corrections.json").read_text(encoding="utf-8"))
        self.assertEqual(len(registry["samples"]), 50)
        statuses = [item["status"] for item in registry["samples"].values()]
        self.assertEqual(statuses.count("resolved_one_based_pdf"), 35)
        self.assertEqual(statuses.count("corrected_explicit"), 2)
        self.assertEqual(statuses.count("unanswerable_no_evidence"), 12)
        self.assertEqual(statuses.count("invalid_question_document_mismatch"), 1)

    def test_answer_scoring_core_cases(self):
        self.assertEqual(score_answer("5", "5", "Int"), 1.0)
        self.assertEqual(score_answer("25%", "25%", "Float"), 1.0)
        self.assertEqual(score_answer("Not answerable", "Not answerable", "None"), 1.0)

    def test_oracle_population_is_audited_and_closed(self):
        root = Path(__file__).resolve().parents[1]
        samples, report = oracle_population(DATASET_ROOT, root / "audit" / "smoke50_page_corrections.json")
        self.assertEqual(len(samples), 37)
        self.assertEqual(report["unanswerable_samples_excluded_from_oracle"], 12)
        self.assertEqual(report["samples_with_invalid_or_missing_evidence"], 1)
        self.assertTrue(all(sample.evidence_pages for sample in samples))

    def test_primary_oracle_output_contract(self):
        root = Path(__file__).resolve().parents[1]
        output = root / "outputs" / "oracle_reader_predictions.jsonl"
        if not output.exists():
            self.skipTest("GPU Oracle output not present")
        rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 37)
        self.assertFalse(any(row.get("error") for row in rows))
        for row in rows:
            self.assertEqual(row["audited_gold_pages"], sorted(row["audited_gold_pages"]))
            self.assertEqual(row["number_of_gold_pages"], len(row["audited_gold_pages"]))
            self.assertEqual(row["visual_tokens_per_page"], 512)
            self.assertEqual(row["max_new_tokens"], 32)
            self.assertFalse(row["do_sample"])

    def test_openai_extractor_matches_official_request_shape(self):
        class FakeUsage:
            def model_dump(self):
                return {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}

        class FakeCompletions:
            def __init__(self):
                self.kwargs = None

            def create(self, **kwargs):
                self.kwargs = kwargs
                return SimpleNamespace(
                    id="chatcmpl-test",
                    model="gpt-4o-test",
                    choices=[SimpleNamespace(message=SimpleNamespace(content="Extracted answer: 5\nAnswer format: Integer"))],
                    usage=FakeUsage(),
                )

        completions = FakeCompletions()
        client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
        root = Path(__file__).resolve().parents[1]
        extractor = OpenAIAnswerExtractor(
            model="gpt-4o",
            prompt_path=root / "eval" / "prompt_for_answer_extraction.md",
            client=client,
        )
        result = extractor.extract("How many?", "There are five.")
        self.assertEqual(result["api_extracted_answer"], "5")
        self.assertEqual(result["api_extracted_format"], "Integer")
        self.assertEqual(completions.kwargs["model"], "gpt-4o")
        self.assertEqual(completions.kwargs["temperature"], 0.0)
        self.assertEqual(completions.kwargs["max_tokens"], 256)
        self.assertEqual(completions.kwargs["messages"][0]["role"], "user")
        self.assertEqual(completions.kwargs["messages"][1]["role"], "assistant")

    def test_reader_comparison_accepts_openai_extracted_field(self):
        root = Path(__file__).resolve().parents[1]
        required = [
            root / "outputs" / "oracle_reader_local_extracted.jsonl",
            root / "outputs" / "oracle_7b_local_extracted.jsonl",
            root / "outputs" / "oracle_3b_ablation_predictions.jsonl",
        ]
        if not all(path.exists() for path in required):
            self.skipTest("Reader ablation artifacts not present")
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            api_inputs = []
            for index, source in enumerate(required[:2]):
                rows = read_jsonl(source)
                for row in rows:
                    row["api_extracted_answer"] = row["local_extracted_answer"]
                    row["api_extraction_model"] = "gpt-4o-test"
                    row["api_extraction_requested_model"] = "gpt-4o-test"
                    row["api_extraction_prompt_sha256"] = "test-prompt-hash"
                    row["api_extraction_config"] = {"temperature": 0.0, "max_tokens": 256}
                    row["api_extracted_score"] = score_answer(
                        row["gold_answer"], row["api_extracted_answer"], row["answer_format"]
                    )
                    row["api_extraction_error"] = None
                destination = temp / f"reader_{index}.jsonl"
                write_jsonl(destination, rows)
                api_inputs.append(destination)
            metrics_3b = temp / "metrics_3b.json"
            metrics_7b = temp / "metrics_7b.json"
            comparison = temp / "comparison.json"
            compare_readers(
                api_inputs[0],
                api_inputs[1],
                required[2],
                root / "audit" / "smoke50_page_corrections.json",
                DATASET_ROOT,
                metrics_3b,
                metrics_7b,
                comparison,
                "api_extracted_answer",
            )
            result = json.loads(comparison.read_text(encoding="utf-8"))
            self.assertEqual(result["metric_status"], "controlled_gpt4o_extracted_reader_ablation")
            self.assertEqual(result["controlled_settings"]["extractor_models"], ["gpt-4o-test"])
            self.assertTrue(metrics_3b.exists())
            self.assertTrue(metrics_7b.exists())


if __name__ == "__main__":
    unittest.main()
