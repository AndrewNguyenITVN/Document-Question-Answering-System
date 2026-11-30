import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.llm import OllamaClient, OllamaStreamCompletion, select_question_focused_text
from app.rag import OUTPUT_LENGTH_WARNING, RagService
from app.schemas import ChunkMetadata


class FakeOllamaResponse:
    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc, _traceback):
        return False

    def raise_for_status(self) -> None:
        return None

    def iter_lines(self, decode_unicode: bool = False):
        del decode_unicode
        yield json.dumps({"response": "partial answer", "done": False})
        yield json.dumps(
            {
                "response": "",
                "done": True,
                "done_reason": "length",
                "eval_count": 4096,
                "prompt_eval_count": 512,
            }
        )


class LengthLimitedLlm:
    def chat_stream(self, _question, _history, _images, _thinking, completion=None):
        yield "partial answer"
        completion.done_reason = "length"
        completion.eval_count = 4096


class OllamaOutputLimitWarningTest(unittest.TestCase):
    @patch("app.llm.requests.post", return_value=FakeOllamaResponse())
    def test_stream_exposes_ollama_done_reason(self, _post):
        settings = SimpleNamespace(
            ollama_base_url="http://localhost:11434",
            ollama_model="qwen3.5:9b",
            context_chunk_max_chars=1100,
            ollama_num_predict=4096,
            ollama_num_ctx=12288,
            ollama_keep_alive="10m",
            ollama_timeout_seconds=600,
        )
        client = OllamaClient(settings)
        completion = OllamaStreamCompletion()

        tokens = list(client.chat_stream("question", [], completion=completion))

        self.assertEqual(tokens, ["partial answer"])
        self.assertEqual(completion.done_reason, "length")
        self.assertEqual(completion.eval_count, 4096)
        self.assertEqual(completion.prompt_eval_count, 512)

    @patch("app.llm.requests.post", return_value=FakeOllamaResponse())
    def test_benchmark_context_uses_configured_limit_instead_of_500_chars(self, post):
        settings = SimpleNamespace(
            ollama_base_url="http://localhost:11434",
            ollama_model="qwen3.5:9b",
            context_chunk_max_chars=1100,
            ollama_num_predict=4096,
            ollama_num_ctx=12288,
            ollama_keep_alive="10m",
            ollama_timeout_seconds=600,
        )
        metadata = ChunkMetadata(
            userId="benchmark:qasper",
            documentId=1,
            documentName="paper.pdf",
            pageNumber=2,
            chunkIndex=0,
            layoutType="paragraph",
            excerpt="short",
            content=("prefix " * 90) + "EVIDENCE_AFTER_500 " + ("suffix " * 100),
            filePath="paper.pdf",
        )

        list(OllamaClient(settings).benchmark_answer_stream("What?", [(metadata, 0.9)], "Str"))

        prompt = post.call_args.kwargs["json"]["prompt"]
        self.assertIn("EVIDENCE_AFTER_500", prompt)

    def test_benchmark_context_focus_can_reach_evidence_after_the_prefix_limit(self):
        content = ("generic introduction " * 180) + (
            "Hashtag prediction for social media has been addressed earlier. "
        ) + ("generic conclusion " * 80)

        selected = select_question_focused_text(
            content,
            "Is hashtag prediction an established task, or something new?",
            1100,
        )

        self.assertLessEqual(len(selected), 1100)
        self.assertIn("addressed earlier", selected)

    def test_rag_stream_emits_warning_without_changing_answer(self):
        service = RagService.__new__(RagService)
        service.settings = SimpleNamespace(retrieval_top_k=15, default_top_k=5, rerank_top_k=5)
        service.llm = LengthLimitedLlm()
        service._prepare_llm = lambda: None
        request = SimpleNamespace(
            documentIds=[],
            question="Explain in detail",
            chatHistory=[],
            images=[],
            thinking=False,
            topK=None,
        )

        events = list(service.ask_stream(request))

        self.assertIn({"type": "token", "text": "partial answer"}, events)
        self.assertIn(
            {
                "type": "warning",
                "code": "output_length",
                "message": OUTPUT_LENGTH_WARNING,
            },
            events,
        )


if __name__ == "__main__":
    unittest.main()
