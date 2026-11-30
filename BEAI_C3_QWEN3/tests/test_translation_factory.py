import unittest

from app.config import get_settings
from app.translation_factory import resolve_translation_model


class TranslationModelResolutionTest(unittest.TestCase):
    def test_ollama_default_sentinel_uses_configured_translation_model(self):
        expected = get_settings().ollama_translation_model

        self.assertEqual(resolve_translation_model("ollama", None), expected)
        self.assertEqual(resolve_translation_model("OLLAMA", "default"), expected)
        self.assertEqual(resolve_translation_model("ollama", "  DEFAULT  "), expected)

    def test_explicit_model_is_preserved(self):
        self.assertEqual(resolve_translation_model("ollama", " qwen2.5:3b-instruct "), "qwen2.5:3b-instruct")
        self.assertEqual(resolve_translation_model("google", "default"), "default")


if __name__ == "__main__":
    unittest.main()
