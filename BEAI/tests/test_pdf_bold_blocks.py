import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pymupdf

from utils import high_level
from utils.converter import Paragraph, is_bold_font_name

FONT_DIR = Path.home() / ".cache" / "babeldoc" / "fonts"
REGULAR_FONT = FONT_DIR / "GoNotoKurrent-Regular.ttf"
BOLD_FONT = FONT_DIR / "GoNotoKurrent-Bold.ttf"

HEADING = "3.1 Data Collection"
BOLD_PARAGRAPH = "Figure 2: The overall architecture of the model."
RUN_IN_LEAD = "Rule-based filtering."
RUN_IN_REST = " We remove questions whose answers come from one table."
BODY = "We collect the corresponding filings from the system."

TRANSLATIONS = {
    HEADING: "3.1 Thu thập dữ liệu",
    BOLD_PARAGRAPH: "Hình 2: Kiến trúc tổng thể của mô hình.",
    RUN_IN_LEAD + RUN_IN_REST: "Lọc dựa trên quy tắc. Chúng tôi loại bỏ câu hỏi.",
    BODY: "Chúng tôi thu thập các hồ sơ tương ứng.",
}

# name, (x0, y0, x1, y1) in top-down page coordinates
LAYOUT_BOXES = [
    ("title", (70, 95, 300, 115)),
    ("figure_caption", (70, 130, 400, 150)),
    ("plain text", (70, 170, 520, 190)),
    ("plain text", (70, 210, 520, 230)),
]


class DictionaryTranslator:
    lang_in = "en"
    lang_out = "vi"

    def translate(self, text):
        return TRANSLATIONS[text.strip()]


class FakeLayoutModel:
    def predict(self, image, imgsz):
        names = {index: box[0] for index, box in enumerate(LAYOUT_BOXES)}
        boxes = [
            types.SimpleNamespace(cls=index, xyxy=np.array(box[1], dtype=float))
            for index, box in enumerate(LAYOUT_BOXES)
        ]
        return [types.SimpleNamespace(names=names, boxes=boxes)]


def build_source_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    page.insert_text((72, 110), HEADING, fontname="tibo", fontsize=11)
    page.insert_text((72, 145), BOLD_PARAGRAPH, fontname="tibo", fontsize=10)
    page.insert_text((72, 185), RUN_IN_LEAD, fontname="tibo", fontsize=10)
    lead_width = pymupdf.get_text_length(RUN_IN_LEAD, fontname="tibo", fontsize=10)
    page.insert_text((72 + lead_width, 185), RUN_IN_REST, fontname="tiro", fontsize=10)
    page.insert_text((72, 225), BODY, fontname="tiro", fontsize=10)
    return document.tobytes()


def spans_by_text(page: pymupdf.Page) -> dict[str, set[str]]:
    """Map each translated block, keyed by its first word, to its span fonts."""
    blocks: dict[str, set[str]] = {}
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"]).strip()
            fonts = {span["font"] for span in line["spans"] if span["text"].strip()}
            if text:
                blocks[text] = fonts
    return blocks


def fonts_of(blocks: dict[str, set[str]], prefix: str) -> set[str]:
    matches = [fonts for text, fonts in blocks.items() if text.startswith(prefix)]
    assert matches, (prefix, list(blocks))
    return set().union(*matches)


class BoldFontNameTest(unittest.TestCase):
    def test_names_used_by_real_papers_are_bold(self):
        for name in (
            "NimbusRomNo9L-Medi",
            "NimbusRomNo9L-MediItal",
            "TimesNewRomanPS-BoldMT",
            "ABCDEF+Times-Bold",
            "LinLibertineTB",
            "LinBiolinumTBI",
            "SFBX1200",
            "CaeciliaLTStd-Heavy",
        ):
            with self.subTest(name=name):
                self.assertTrue(is_bold_font_name(name))

    def test_regular_names_are_not_bold(self):
        for name in (
            "NimbusRomNo9L-Regu",
            "NimbusRomNo9L-ReguItal",
            "TimesNewRomanPSMT",
            "LinLibertineT",
            "LinLibertineTI",
            "Roboto-Medium",
            "SFRM1000",
            "CaeciliaLTStd-Light",
        ):
            with self.subTest(name=name):
                self.assertFalse(is_bold_font_name(name))


class ParagraphBoldRatioTest(unittest.TestCase):
    def make(self, bold, total):
        paragraph = Paragraph(0, 0, 0, 0, 0, 0, 10, False)
        paragraph.bold_chars = bold
        paragraph.text_chars = total
        return paragraph

    def test_block_is_bold_only_when_almost_entirely_bold(self):
        self.assertTrue(self.make(19, 19).is_bold)
        self.assertTrue(self.make(18, 20).is_bold)
        self.assertFalse(self.make(17, 20).is_bold)
        self.assertFalse(self.make(21, 75).is_bold)

    def test_block_without_text_is_not_bold(self):
        self.assertFalse(self.make(0, 0).is_bold)


class BoldFontDownloadTest(unittest.TestCase):
    def setUp(self):
        high_level.download_remote_bold_font.cache_clear()
        self.addCleanup(high_level.download_remote_bold_font.cache_clear)

    def test_failed_download_does_not_stop_translation(self):
        # The asset helper calls exit(1) when no font mirror is reachable.
        with mock.patch.object(
            high_level, "download_remote_fonts", return_value="/fonts/Missing-Regular.ttf"
        ), mock.patch.object(high_level, "get_font_and_metadata", side_effect=SystemExit(1)):
            self.assertIsNone(high_level.download_remote_bold_font("vi"))


@unittest.skipUnless(
    REGULAR_FONT.exists() and BOLD_FONT.exists(),
    "GoNotoKurrent fonts are not cached on this machine",
)
class BoldBlockRenderingTest(unittest.TestCase):
    def translate(self):
        mono, _ = high_level.translate_stream(
            stream=build_source_pdf(),
            translator=DictionaryTranslator(),
            thread=1,
            model=FakeLayoutModel(),
        )
        return spans_by_text(pymupdf.open(stream=mono)[0])

    def test_only_wholly_bold_blocks_use_bold_fonts(self):
        blocks = self.translate()

        for prefix in ("3.1 Thu", "Hình 2"):
            with self.subTest(block=prefix):
                fonts = fonts_of(blocks, prefix)
                self.assertTrue(all("Bold" in font for font in fonts), fonts)
                self.assertIn("Times-Bold", fonts)

        for prefix in ("Lọc", "Chúng"):
            with self.subTest(block=prefix):
                fonts = fonts_of(blocks, prefix)
                self.assertFalse(any("Bold" in font for font in fonts), fonts)

    def test_vietnamese_marks_render_from_the_bold_font(self):
        document = pymupdf.open(
            stream=high_level.translate_stream(
                stream=build_source_pdf(),
                translator=DictionaryTranslator(),
                thread=1,
                model=FakeLayoutModel(),
            )[0]
        )
        text = document[0].get_text()

        self.assertIn("Thu thập dữ liệu", text)

    def test_missing_bold_font_falls_back_to_regular_fonts(self):
        with mock.patch.object(high_level, "download_remote_bold_font", return_value=None):
            blocks = self.translate()

        fonts = fonts_of(blocks, "3.1 Thu")
        self.assertFalse(any("Bold" in font for font in fonts), fonts)


if __name__ == "__main__":
    unittest.main()
