import json
import tempfile
import threading
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

from app.mmlongbench import (
    MMLongBenchManager,
    benchmark_citation_sources,
    benchmark_prompt_answer_format,
    extract_prediction,
    matches_evidence_filter,
    parse_citation_pages,
    parse_samples,
    score_answer,
    select_samples,
    same_document_name,
    summarize_results,
)
from app.schemas import ChunkMetadata


class MMLongBenchTest(unittest.TestCase):
    def test_parses_official_string_encoded_fields(self):
        payload = [{
            "doc_id": "report.pdf",
            "doc_type": "Report",
            "question": "What?",
            "answer": "['A', 'B']",
            "evidence_pages": "[3, 5]",
            "evidence_sources": "['Table', 'Pure-text (Plain-text)']",
            "answer_format": "List",
        }]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "samples.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            sample = parse_samples(path)[0]
        self.assertEqual(sample["evidencePages"], [3, 5])
        self.assertEqual(sample["evidenceSources"], ["Table", "Pure-text (Plain-text)"])
        self.assertTrue(matches_evidence_filter(sample, "table"))
        self.assertFalse(matches_evidence_filter(sample, "visual"))

    def test_official_style_scorer(self):
        self.assertEqual(score_answer("18.29%", "18.29%", "Float"), 1.0)
        self.assertEqual(score_answer("8", "8.0", "Int"), 1.0)
        self.assertEqual(score_answer("Not answerable", "Not answerable", "None"), 1.0)
        self.assertEqual(score_answer("['Circle', 'Rectangle']", "['Rectangle', 'Circle']", "List"), 1.0)
        self.assertEqual(score_answer("['Google Play store', '1.3']", "['Google Play Store', 1.5]", "List"), 0.0)
        self.assertEqual(score_answer("['1', '2', '3']", "['3', '2', '1']", "List"), 1.0)

    def test_prediction_and_citation_extraction(self):
        answer = "Answer: 18.29% [Independents-Report.pdf, page 3] and [Independents-Report.pdf, page 5]"
        self.assertEqual(extract_prediction(answer, "Float"), "18.29%")
        self.assertEqual(parse_citation_pages(answer), [3, 5])

    def test_benchmark_citations_are_built_from_unique_chunk_metadata(self):
        metadata = ChunkMetadata(
            userId="benchmark",
            documentId=7,
            documentName="paper.pdf",
            pageNumber=3,
            chunkIndex=11,
            layoutType="text",
            excerpt="Evidence",
            content="Evidence",
            filePath="paper.pdf",
        )
        sources = benchmark_citation_sources([(metadata, 0.9), (metadata, 0.8)])
        self.assertEqual(sources, [{
            "evidenceChunkId": "7:11",
            "documentId": 7,
            "documentName": "paper.pdf",
            "pageNumber": 3,
            "chunkIndex": 11,
        }])

    def test_boolean_format_is_inferred_without_using_the_gold_answer(self):
        self.assertEqual(
            benchmark_prompt_answer_format("Do the authors report an ablation?", "Str"),
            "Boolean",
        )
        self.assertEqual(
            benchmark_prompt_answer_format("What ablation do the authors report?", "Str"),
            "Str",
        )
        self.assertEqual(
            benchmark_prompt_answer_format(
                "Is this hashtag prediction task established, or something new?", "Str"
            ),
            "Str",
        )
        self.assertEqual(extract_prediction("Yes, they do.", "Boolean"), "Yes")

    def test_list_format_is_inferred_without_using_gold_answers(self):
        self.assertEqual(
            benchmark_prompt_answer_format("What are the baselines?", "Str"),
            "List",
        )

    def test_short_span_format_is_inferred_without_using_gold_answers(self):
        self.assertEqual(
            benchmark_prompt_answer_format("What is the state-of-the-art model for the task?", "Str"),
            "Short",
        )
        self.assertEqual(
            benchmark_prompt_answer_format("What evaluation protocols are provided?", "Str"),
            "List",
        )

    def test_summary_keeps_retrieval_and_generation_metrics_separate(self):
        result = {
            "answerable": True,
            "answerScore": 1.0,
            "prediction": "A",
            "evidencePages": [2],
            "hitAtK": True,
            "recallAtK": 1.0,
            "reciprocalRank": 0.5,
            "citationPrecision": 1.0,
            "citationRecall": 1.0,
            "evidenceSources": ["Table"],
            "docType": "Report",
            "answerFormat": "Str",
            "latencyMs": {"total": 100},
        }
        summary = summarize_results([result])
        self.assertEqual(summary["answerAccuracy"], 1.0)
        self.assertEqual(summary["pageHitRate"], 1.0)
        self.assertEqual(summary["avgLatencyMs"], 100.0)

    def test_retrieval_only_summary_marks_generation_metrics_unavailable(self):
        result = {
            "answerable": True, "answerScore": None, "evidencePages": [2], "hitAtK": True,
            "recallAtK": 1.0, "reciprocalRank": 1.0, "citationPrecision": None,
            "citationRecall": None, "evidenceSources": ["Table"], "docType": "Report",
            "answerFormat": "Str", "latencyMs": {"total": 10},
        }
        summary = summarize_results([result])
        self.assertIsNone(summary["answerAccuracy"])
        self.assertIsNone(summary["officialF1"])
        self.assertIsNone(summary["meanCitationRecall"])
        self.assertEqual(summary["pageHitRate"], 1.0)

    def test_unanswerable_group_marks_page_metric_unavailable(self):
        result = {
            "answerable": False, "answerScore": 1.0, "evidencePages": [], "hitAtK": None,
            "recallAtK": None, "reciprocalRank": None, "citationPrecision": None,
            "citationRecall": None, "evidenceSources": [], "docType": "Report",
            "answerFormat": "Str", "latencyMs": {"total": 10},
        }
        summary = summarize_results([result])
        unanswerable = next(row for row in summary["byEvidenceSource"] if row["name"] == "Unanswerable")
        self.assertIsNone(unanswerable["pageHitRate"])

    def test_random_sampling_is_reproducible_and_does_not_change_full_runs(self):
        samples = [{"id": index} for index in range(20)]
        first = select_samples(samples, 6, "random", 42)
        second = select_samples(samples, 6, "random", 42)
        other_seed = select_samples(samples, 6, "random", 7)

        self.assertEqual(first, second)
        self.assertNotEqual(first, other_seed)
        self.assertEqual(select_samples(samples, 0, "random", 42), samples)

    def test_open_corpus_document_identity_is_part_of_evidence_matching(self):
        self.assertTrue(same_document_name(r"C:\\bench\\Report.PDF", "report.pdf"))
        self.assertFalse(same_document_name("wrong.pdf", "report.pdf"))

    def test_dataset_is_not_ready_until_every_referenced_pdf_exists(self):
        payload = [
            {"doc_id": "a.pdf", "question": "A?", "answer": "A", "evidence_pages": "[1]"},
            {"doc_id": "b.pdf", "question": "B?", "answer": "B", "evidence_pages": "[1]"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            documents = root / "documents"
            documents.mkdir()
            (root / "samples.json").write_text(json.dumps(payload), encoding="utf-8")
            (documents / "a.pdf").write_bytes(b"%PDF-test")
            manager = MMLongBenchManager.__new__(MMLongBenchManager)
            manager.dataset_dir = root
            manager.dataset_meta_path = root / "dataset-meta.json"
            incomplete = manager._dataset_info()
            self.assertFalse(incomplete["ready"])
            self.assertEqual(incomplete["missingDocumentNames"], ["b.pdf"])
            (documents / "b.pdf").write_bytes(b"%PDF-test")
            self.assertTrue(manager._dataset_info()["ready"])

    def test_run_finishes_all_retrieval_before_switching_once_to_generation(self):
        events = []

        class Coordinator:
            def acquire(self, *args, **kwargs):
                return nullcontext()

            def set_phase(self, phase):
                events.append(phase)

            def prepare_ollama_phase(self, model):
                events.append("switch_to_ollama")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = MMLongBenchManager.__new__(MMLongBenchManager)
            manager.settings = SimpleNamespace(
                embedding_model="embed",
                reranker_model="rerank",
                ollama_model="llm",
                qdrant_collection="chunks",
            )
            manager.coordinator = Coordinator()
            manager._cancel = threading.Event()
            manager._lock = threading.Lock()
            manager._active = None
            manager.runs_dir = root / "runs"
            manager.runs_dir.mkdir()
            manager.manifest_path = root / "manifest.json"
            manager.dataset_meta_path = root / "dataset-meta.json"
            manager.manifest_path.write_text(json.dumps({"documents": {"a.pdf": {"status": "indexed", "documentId": 1}}}), encoding="utf-8")
            manager.dataset_meta_path.write_text("{}", encoding="utf-8")
            samples = [
                {"docId": "a.pdf", "docType": "Report", "question": "Q1", "answer": "A", "answerFormat": "Str", "evidencePages": [1], "evidenceSources": ["Text"]},
                {"docId": "a.pdf", "docType": "Report", "question": "Q2", "answer": "B", "answerFormat": "Str", "evidencePages": [1], "evidenceSources": ["Text"]},
            ]
            manager._load_dataset = lambda: (samples, root)

            def retrieve(sample, document_ids, config):
                events.append("retrieve:" + sample["question"])
                return ({
                    "docId": sample["docId"], "docType": sample["docType"], "question": sample["question"],
                    "expectedAnswer": sample["answer"], "answerFormat": "Str", "evidencePages": [1],
                    "evidenceSources": ["Text"], "answerable": True, "hitAtK": True, "recallAtK": 1.0,
                    "reciprocalRank": 1.0, "answerScore": None, "prediction": None, "citationPrecision": None,
                    "citationRecall": None, "latencyMs": {"total": 1}, "candidates": [],
                }, [])

            def generate(sample, result, contexts):
                events.append("generate:" + sample["question"])
                result["answerScore"] = 1.0
                result["prediction"] = sample["answer"]
                return True

            manager._retrieve_question = retrieve
            manager._generate_answer = generate
            manager._run({"retrievalMode": "dense_rerank", "maxQuestions": 2, "generateAnswers": True})

        self.assertEqual(events, [
            "benchmark_retrieval", "retrieve:Q1", "retrieve:Q2", "switch_to_ollama", "generate:Q1", "generate:Q2"
        ])

    def test_generation_stops_between_streamed_tokens_when_cancelled(self):
        manager = MMLongBenchManager.__new__(MMLongBenchManager)
        manager._cancel = threading.Event()
        manager._lock = threading.Lock()
        manager._active_http_response = None

        class Llm:
            def answer_stream(inner_self, *args, **kwargs):
                yield "first"
                manager._cancel.set()
                yield "second"

            def extract_benchmark_answer(inner_self, *args, **kwargs):
                raise AssertionError("extraction must not start after cancellation")

        manager.rag = SimpleNamespace(llm=Llm())
        result = {"latencyMs": {"embedding": 1, "search": 1, "rerank": 1}}
        sample = {"question": "Q", "answerFormat": "Str", "answer": "A", "evidencePages": []}
        self.assertFalse(manager._generate_answer(sample, result, [(object(), 1.0)]))
        self.assertIsNone(result.get("generatedAnswer"))

    def test_cancel_closes_the_active_ollama_stream(self):
        manager = MMLongBenchManager.__new__(MMLongBenchManager)
        manager._cancel = threading.Event()
        manager._lock = threading.Lock()
        manager._active = {"kind": "run", "status": "running"}

        class Response:
            closed = False
            closed_event = threading.Event()

            def close(inner_self):
                inner_self.closed = True
                inner_self.closed_event.set()

        response = Response()
        manager._active_http_response = response

        status = manager.cancel()

        self.assertTrue(manager._cancel.is_set())
        self.assertTrue(response.closed_event.wait(timeout=1))
        self.assertTrue(response.closed)
        self.assertTrue(status["cancelRequested"])


if __name__ == "__main__":
    unittest.main()
