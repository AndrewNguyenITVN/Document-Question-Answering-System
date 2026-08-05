import unittest

from app.markdown_processor import translate_markdown


TRANSLATIONS = {
    "Guide": "Hướng dẫn",
    "Welcome to the ⟪DQAS_MD_0000⟫project⟪DQAS_MD_0001⟫.": "Chào mừng đến với ⟪DQAS_MD_0000⟫dự án⟪DQAS_MD_0001⟫.",
    "First item": "Mục đầu tiên",
    "Name": "Tên",
    "Description": "Mô tả",
    "Server": "Máy chủ",
    "Runs the API": "Chạy API",
    "Read the docs at ⟪DQAS_MD_0000⟫": "Đọc tài liệu tại ⟪DQAS_MD_0000⟫",
}


def fake_translate(text: str) -> str:
    return TRANSLATIONS.get(text, text)


class MarkdownProcessorTest(unittest.TestCase):
    def test_preserves_structure_and_translates_table_cells(self):
        source = (
            "# Guide\n\n"
            "Welcome to the **project**.\n\n"
            "- [x] First item\n\n"
            "| Name | Description |\n"
            "| :--- | ---: |\n"
            "| Server | Runs the API |\n"
        )

        translated, stats = translate_markdown(source, fake_translate, max_workers=2)

        self.assertIn("# Hướng dẫn", translated)
        self.assertIn("Chào mừng đến với **dự án**.", translated)
        self.assertIn("- [x] Mục đầu tiên", translated)
        self.assertIn("| Tên | Mô tả |", translated)
        self.assertIn("| :--- | ---: |", translated)
        self.assertIn("| Máy chủ | Chạy API |", translated)
        self.assertEqual(stats.sections, 1)
        self.assertEqual(stats.tables, 1)

    def test_preserves_code_front_matter_urls_and_line_endings(self):
        source = (
            "---\r\n"
            "title: Guide\r\n"
            "---\r\n"
            "# Guide\r\n"
            "Read the docs at https://example.com/docs.\r\n"
            "```python\r\n"
            'print("Guide")\r\n'
            "```\r\n"
        )

        translated, _ = translate_markdown(source, fake_translate)

        self.assertIn("title: Guide\r\n", translated)
        self.assertIn("# Hướng dẫn\r\n", translated)
        self.assertIn("Đọc tài liệu tại https://example.com/docs.\r\n", translated)
        self.assertIn('print("Guide")\r\n', translated)

    def test_escapes_new_pipes_inside_translated_table_cell(self):
        source = "| Value | Note |\n| --- | --- |\n| A | B |\n"

        def translator(text: str) -> str:
            return "one | two" if text == "B" else text

        translated, _ = translate_markdown(source, translator)

        self.assertIn("| A | one \\| two |", translated)

    def test_chunks_long_paragraphs_before_calling_provider(self):
        source = (
            "Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda. "
            "Mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega. "
            "Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda.\n"
        )
        calls: list[str] = []

        def translator(text: str) -> str:
            calls.append(text)
            return text.upper()

        translated, _ = translate_markdown(
            source,
            translator,
            max_workers=1,
            max_fragment_chars=20,
        )

        self.assertEqual(translated, source.upper())
        self.assertGreater(len(calls), 1)
        self.assertTrue(all(len(call) <= 100 for call in calls))

    def test_falls_back_without_losing_inline_markdown_when_provider_changes_placeholders(self):
        source = "Read `config.yml` now.\n"

        def translator(text: str) -> str:
            if "DQAS_MD" in text:
                return "provider removed the placeholder"
            return {"Read": "Đọc", "now.": "ngay."}.get(text, text)

        translated, _ = translate_markdown(source, translator, max_workers=1)

        self.assertEqual(translated, "Đọc `config.yml` ngay.\n")

    def test_keeps_source_fragment_when_provider_returns_empty_text(self):
        translated, _ = translate_markdown("# Important\n", lambda _: "", max_workers=1)

        self.assertEqual(translated, "# Important\n")


if __name__ == "__main__":
    unittest.main()
