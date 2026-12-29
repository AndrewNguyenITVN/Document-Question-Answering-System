import tempfile
import unittest
from pathlib import Path

import fitz
from app.qasper import (
    QasperBenchmarkManager,
    build_qasper_v2_chunks,
    convert_questions,
    evidence_context_metrics,
    qasper_evidence_texts,
    qasper_token_f1,
    render_paper_pdf,
)
from app.context_selector import select_structured_contexts
from app.schemas import ChunkMetadata


class QasperBenchmarkTest(unittest.TestCase):
    def test_text_primary_filter_excludes_unanswerable_samples(self):
        manager = QasperBenchmarkManager.__new__(QasperBenchmarkManager)
        answerable = {"answer": "BGE-M3", "answerFormat": "Str", "evidenceSources": ["QASPER Text"]}
        unanswerable = {"answer": "Not answerable", "answerFormat": "None", "evidenceSources": ["QASPER Text"]}
        self.assertTrue(manager._matches_run_filter(answerable, "text"))
        self.assertFalse(manager._matches_run_filter(unanswerable, "text"))
        self.assertTrue(manager._matches_run_filter(unanswerable, "all"))

    def test_render_and_convert_preserves_evidence_page(self):
        paper = {
            "id": "paper-1",
            "title": "A test paper",
            "abstract": "Short abstract.",
            "full_text": {
                "section_name": ["Results"],
                "paragraphs": [["The measured result is forty two and is reproducible."]],
            },
            "qas": {
                "question": ["What is the measured result?"],
                "question_id": ["question-1"],
                "answers": [{"answer": [{
                    "unanswerable": False,
                    "extractive_spans": ["forty two"],
                    "yes_no": None,
                    "free_form_answer": "",
                    "evidence": ["The measured result is forty two and is reproducible."],
                }]}],
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "paper.pdf"
            mapping = render_paper_pdf(paper, pdf_path)
            rows = convert_questions(paper, pdf_path.name, mapping)
            with fitz.open(pdf_path) as document:
                self.assertGreaterEqual(document.page_count, 1)
            self.assertEqual(rows[0]["answer"], "forty two")
            self.assertEqual(rows[0]["evidence_pages"], [1])
            self.assertEqual(rows[0]["evidence_sources"], ["QASPER Text"])
            self.assertEqual(
                rows[0]["evidence_texts"],
                ["The measured result is forty two and is reproducible."],
            )

    def test_gold_evidence_context_does_not_leak_reference_answer(self):
        manager = QasperBenchmarkManager.__new__(QasperBenchmarkManager)
        manager.benchmark_user = "benchmark:qasper"
        manager.dataset_dir = Path("benchmark-fixture")
        sample = {
            "sampleId": "question-1",
            "docId": "paper.pdf",
            "question": "What is reported?",
            "answer": "SECRET_REFERENCE_ANSWER",
            "answers": ["SECRET_REFERENCE_ANSWER"],
            "evidencePages": [3],
            "goldEvidenceTexts": ["The paper reports a statistically significant improvement."],
        }

        contexts = manager._generation_contexts(
            sample,
            retrieved_contexts=[],
            config={"contextMode": "gold_evidence"},
        )

        self.assertEqual(len(contexts), 1)
        metadata, score = contexts[0]
        self.assertEqual(score, 1.0)
        self.assertEqual(metadata.pageNumber, 3)
        self.assertTrue(metadata.extra["oracle"])
        self.assertNotIn("SECRET_REFERENCE_ANSWER", metadata.content)

    def test_unanswerable_oracle_has_no_context(self):
        manager = QasperBenchmarkManager.__new__(QasperBenchmarkManager)
        sample = {
            "sampleId": "question-2",
            "docId": "paper.pdf",
            "question": "Not stated?",
            "answer": "Not answerable",
            "answers": ["Not answerable"],
            "evidencePages": [],
            "goldEvidenceTexts": [],
        }
        self.assertEqual(
            manager._generation_contexts(sample, [], {"contextMode": "gold_evidence"}),
            [],
        )

    def test_evidence_helper_removes_float_markers_and_duplicates(self):
        annotations = [
            {"evidence": ["Paragraph A", "FLOAT SELECTED: Figure 1"]},
            {"evidence": ["Paragraph A", "Paragraph B"]},
        ]
        self.assertEqual(qasper_evidence_texts(annotations), ["Paragraph A", "Paragraph B"])

    def test_token_f1_uses_qasper_style_normalization(self):
        self.assertEqual(qasper_token_f1("The forty-two", "forty two"), 1.0)
        self.assertEqual(qasper_token_f1("unrelated", "forty two"), 0.0)

    def test_evidence_metrics_measure_prompt_truncation(self):
        class Context:
            content = "noise " * 100 + "exact evidence alpha beta gamma"
            excerpt = ""

        metrics = evidence_context_metrics(
            ["exact evidence alpha beta gamma"],
            [(Context(), 1.0)],
            "What is the exact evidence?",
            80,
        )
        self.assertEqual(metrics["evidenceTokenRecall"], 1.0)
        self.assertLess(metrics["promptEvidenceTokenRecall"], 1.0)
        self.assertGreater(metrics["evidenceTruncationLoss"], 0.0)

    def test_v2_chunks_preserve_heading_hierarchy_and_all_pages(self):
        paper = {
            "title": "Structured paper",
            "abstract": "Abstract text.",
            "full_text": {
                "section_name": ["Experiments", "Experiments ::: Results"],
                "paragraphs": [
                    [["setup"]],
                    [["evidence"]],
                ],
            },
        }
        # QASPER paragraphs are strings; use a long one to cross a deterministic page boundary.
        paper["full_text"]["paragraphs"] = [
            ["setup paragraph"],
            ["cross page evidence " * 700],
        ]
        chunks, parent_count = build_qasper_v2_chunks(
            paper, "paper.pdf", 7, "benchmark:qasper:v2", Path("paper.pdf")
        )

        self.assertGreaterEqual(parent_count, 3)
        result_chunks = [chunk for chunk in chunks if chunk.sectionTitle == "Results"]
        self.assertTrue(result_chunks)
        self.assertTrue(all(chunk.headingPath == ["Experiments", "Results"] for chunk in result_chunks))
        self.assertTrue(all(chunk.sectionKey == "experiments-results" for chunk in result_chunks))
        self.assertTrue(any(len(chunk.extra["pageNumbers"]) > 1 for chunk in result_chunks))
        self.assertTrue(all(chunk.extra.get("parentContent") for chunk in result_chunks))

    def test_v2_parent_collapse_deduplicates_child_windows(self):
        def child(parent_index, page, text):
            return ChunkMetadata(
                userId="benchmark:qasper:v2",
                documentId=1,
                documentName="paper.pdf",
                pageNumber=page,
                chunkIndex=parent_index * 10,
                layoutType="paragraph_child",
                excerpt=text,
                content=text,
                filePath="paper.pdf",
                sectionTitle="Results",
                sectionKey="results",
                extra={
                    "parentIndex": parent_index,
                    "parentContent": text,
                    "pageNumbers": [page],
                },
            )

        first = child(0, 1, "alpha")
        overlap = first.model_copy(update={"chunkIndex": 1, "content": "alpha overlap"})
        result = select_structured_contexts(
            [(first, 0.9, 0.9), (overlap, 0.8, 0.8)], 5
        )

        self.assertEqual(result.collapsed_children, 1)
        self.assertEqual([row[0].chunkIndex for row in result.ranked], [0])


if __name__ == "__main__":
    unittest.main()
