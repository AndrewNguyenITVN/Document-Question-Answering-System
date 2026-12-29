import json
import unittest
from unittest.mock import patch

from app.config import Settings
from app.llm import GeminiClient, create_llm_client
from app.schemas import ChunkMetadata


class FakeGeminiResponse:
    status_code = 200
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def close(self):
        return None

    def raise_for_status(self):
        return None

    def iter_lines(self, decode_unicode=True):
        del decode_unicode
        first = {
            "candidates": [{"content": {"parts": [{"text": "BiLSTM+CNN "}]}}]
        }
        final = {
            "candidates": [{
                "content": {"parts": [{"text": "[paper.pdf, page 2]"}]},
                "finishReason": "STOP",
            }],
            "usageMetadata": {
                "promptTokenCount": 100,
                "candidatesTokenCount": 8,
                "thoughtsTokenCount": 0,
            },
        }
        yield "data: " + json.dumps(first)
        yield "data: " + json.dumps(final)


def gemini_settings(**overrides):
    values = {
        "llm_provider": "gemini",
        "gemini_api_key": "test-secret",
        "gemini_model": "gemini-2.5-flash",
        "gemini_max_retries": 0,
        "context_chunk_max_chars": 2500,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


class GeminiClientTest(unittest.TestCase):
    @patch("app.llm.requests.post", return_value=FakeGeminiResponse())
    def test_benchmark_stream_uses_header_and_disables_thinking(self, post):
        client = GeminiClient(gemini_settings())
        metadata = ChunkMetadata(
            userId="benchmark",
            documentId=1,
            documentName="paper.pdf",
            pageNumber=2,
            chunkIndex=0,
            layoutType="text",
            excerpt="The model is BiLSTM+CNN.",
            content="The model is BiLSTM+CNN.",
            filePath="paper.pdf",
        )

        answer = "".join(
            client.benchmark_answer_stream(
                "Which model is used?", [(metadata, 0.9)], "Str", abortable=True
            )
        )

        self.assertEqual(answer, "BiLSTM+CNN [paper.pdf, page 2]")
        _, kwargs = post.call_args
        self.assertNotIn("test-secret", post.call_args.args[0])
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], "test-secret")
        generation = kwargs["json"]["generationConfig"]
        self.assertEqual(generation["thinkingConfig"]["thinkingBudget"], 0)
        self.assertEqual(generation["maxOutputTokens"], 128)
        serialized_prompt = json.dumps(kwargs["json"])
        self.assertIn("Do not include citations or reasoning", serialized_prompt)
        self.assertNotIn("minimal final answer plus one citation", serialized_prompt)

    def test_benchmark_extraction_is_local_and_does_not_change_answer(self):
        client = GeminiClient(gemini_settings())
        answer = "BiLSTM+CNN [paper.pdf, page 2]"
        self.assertEqual(
            client.extract_benchmark_answer("Which model?", answer, "Str"),
            answer,
        )
        self.assertFalse(client.requires_benchmark_extraction)

    def test_missing_key_fails_with_actionable_message(self):
        client = GeminiClient(gemini_settings(gemini_api_key=None))
        with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY"):
            list(client.chat_stream("Hello", []))

    def test_factory_keeps_ollama_default_and_selects_gemini_explicitly(self):
        self.assertEqual(create_llm_client(Settings(_env_file=None)).__class__.__name__, "OllamaClient")
        self.assertIsInstance(create_llm_client(gemini_settings()), GeminiClient)


if __name__ == "__main__":
    unittest.main()
