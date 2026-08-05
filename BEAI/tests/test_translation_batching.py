import unittest

from app.markdown_processor import translate_markdown
from services.translator import OllamaTranslator


class FakeTranslator:
    def __init__(self):
        self.calls: list[str] = []

    def translate(self, text: str) -> str:
        self.calls.append(text)
        return text.upper()

    def translate_many(self, texts: list[str]) -> list[str]:
        raise AssertionError("Markdown must use the inline-safe translation path")


class TranslationIndividualTest(unittest.TestCase):
    def test_formula_only_fragment_does_not_call_translation_model(self):
        translator = object.__new__(OllamaTranslator)

        self.assertFalse(translator._should_translate("{v0}"))
        self.assertFalse(translator._should_translate("({ v 12 })"))
        self.assertTrue(translator._should_translate("See {v0} for details"))

    def test_pdf_blocks_are_translated_individually_and_returned_in_source_order(self):
        translator = object.__new__(OllamaTranslator)
        translator.parallel_requests = 2
        translator.ignore_cache = True
        translator.cache = type(
            "FakeCache",
            (),
            {"get": lambda self, text: None, "set": lambda self, source, translated: None},
        )()
        translator.translate = lambda text, ignore_cache=False: text.upper()

        self.assertEqual(
            translator.translate_many(["first", "second", "third"]),
            ["FIRST", "SECOND", "THIRD"],
        )

    def test_markdown_keeps_inline_syntax_on_safe_path(self):
        translator = FakeTranslator()
        translated, stats = translate_markdown(
            "# Guide\n\nRead [the docs](https://example.com) and `config.yml`.\n",
            translator.translate,
            max_workers=1,
        )

        self.assertIn("# GUIDE", translated)
        self.assertIn("[the docs](https://example.com)", translated.lower())
        self.assertIn("`config.yml`", translated)
        self.assertGreaterEqual(len(translator.calls), 2)
        self.assertEqual(stats.translated_fragments, 2)


if __name__ == "__main__":
    unittest.main()
