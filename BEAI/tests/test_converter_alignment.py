import types
import unittest
from pathlib import Path

import numpy as np
import pymupdf

from utils import high_level
from utils.converter import Paragraph, detect_page_title_id, is_centered_block

PAGE_WIDTH = 595.0
FONT_DIR = Path.home() / ".cache" / "babeldoc" / "fonts"

# A prompt box like the one in FinLongDocQA's appendix: every line starts at
# x=80 and the longest line reaches x=515, so the block's box is centered.
LEFT_ALIGNED_LINES = [
    "Q1: What is the Inventory turnover ratio in percentage of the company in 2002?",
    "A1: Inventory turnover ratio = COGS / average inventory = 147.82 for the year",
    "of the report.",
]
CENTERED_LINES = ["Jane Doe", "University of Somewhere", "Some City, Some Country"]


def paragraph_with_lines(lines, size=10.0):
    paragraph = Paragraph(0, lines[0][0], 0, 0, 0, 0, size, len(lines) > 1)
    paragraph.x0 = min(line[0] for line in lines)
    paragraph.x1 = max(line[1] for line in lines)
    paragraph.lines = [list(line) for line in lines]
    return paragraph


class CenteredBlockTest(unittest.TestCase):
    def test_left_aligned_lines_in_a_centered_box_are_not_centered(self):
        block = paragraph_with_lines([(80, 515), (80, 490), (80, 160)])

        self.assertFalse(is_centered_block(block, PAGE_WIDTH))

    def test_justified_paragraph_with_indent_is_not_centered(self):
        block = paragraph_with_lines([(90, 515), (80, 515), (80, 515), (80, 300)])

        self.assertFalse(is_centered_block(block, PAGE_WIDTH))

    def test_lines_sharing_a_center_are_centered(self):
        block = paragraph_with_lines([(247, 348), (200, 395), (180, 415)])

        self.assertTrue(is_centered_block(block, PAGE_WIDTH))

    def test_single_line_at_page_center_is_centered(self):
        self.assertTrue(is_centered_block(paragraph_with_lines([(220, 375)]), PAGE_WIDTH))

    def test_block_away_from_page_center_is_not_centered(self):
        block = paragraph_with_lines([(80, 200), (100, 180)])

        self.assertFalse(is_centered_block(block, PAGE_WIDTH))

    def test_centered_title_with_nearly_equal_lines_is_centered(self):
        block = paragraph_with_lines([(92, 503), (96, 499)], size=17.2)

        self.assertTrue(is_centered_block(block, PAGE_WIDTH))


class PageTitleTest(unittest.TestCase):
    def test_left_aligned_block_at_the_top_is_not_the_title(self):
        block = paragraph_with_lines([(80, 515), (80, 508), (80, 150)])
        block.y0, block.y1 = 700, 735

        self.assertIsNone(detect_page_title_id([block], PAGE_WIDTH, 842))

    def test_centered_multi_line_title_is_still_found(self):
        title = paragraph_with_lines([(110, 485), (170, 425)], size=17.2)
        title.y0, title.y1 = 700, 740

        self.assertEqual(detect_page_title_id([title], PAGE_WIDTH, 842), 0)


class RecordingTranslator:
    lang_in = "en"
    lang_out = "vi"

    def __init__(self):
        self.sources = []

    def translate(self, text):
        self.sources.append(text)
        return text


class FakeLayoutModel:
    def __init__(self, boxes):
        self.boxes = boxes

    def predict(self, image, imgsz):
        names = {index: "plain text" for index in range(len(self.boxes))}
        boxes = [
            types.SimpleNamespace(cls=index, xyxy=np.array(box, dtype=float))
            for index, box in enumerate(self.boxes)
        ]
        return [types.SimpleNamespace(names=names, boxes=boxes)]


def build_source_pdf() -> tuple[bytes, list[tuple[float, ...]]]:
    document = pymupdf.open()
    page = document.new_page(width=PAGE_WIDTH, height=842)
    size = 8.5
    # Size the prompt text so its longest line ends at x=515, as in the paper.
    longest = max(pymupdf.get_text_length(text, fontname="helv", fontsize=1) for text in LEFT_ALIGNED_LINES)
    prompt_size = (515 - 80) / longest
    for line_index, text in enumerate(LEFT_ALIGNED_LINES):
        page.insert_text(
            (80, 120 + 1.3 * prompt_size * line_index),
            text,
            fontname="helv",
            fontsize=prompt_size,
        )
    for line_index, text in enumerate(CENTERED_LINES):
        width = pymupdf.get_text_length(text, fontname="helv", fontsize=size)
        page.insert_text(
            ((PAGE_WIDTH - width) / 2, 300 + 11 * line_index),
            text,
            fontname="helv",
            fontsize=size,
        )
    boxes = [(75, 105, 520, 170), (150, 290, 445, 330)]
    return document.tobytes(), boxes


def output_lines(page: pymupdf.Page, top: float, bottom: float):
    lines = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            x0, y0, x1, _ = line["bbox"]
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text and top <= y0 <= bottom:
                lines.append((x0, x1, text))
    return lines


@unittest.skipUnless(
    (FONT_DIR / "GoNotoKurrent-Regular.ttf").exists(),
    "GoNotoKurrent font is not cached on this machine",
)
class AlignmentRenderingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, boxes = build_source_pdf()
        cls.translator = RecordingTranslator()
        mono, _ = high_level.translate_stream(
            stream=source,
            translator=cls.translator,
            thread=1,
            model=FakeLayoutModel(boxes),
        )
        cls.page = pymupdf.open(stream=mono)[0]

    def test_left_aligned_block_is_translated(self):
        sent = " ".join(self.translator.sources)

        self.assertIn("Inventory turnover ratio", sent)

    def test_left_aligned_block_keeps_its_left_edge(self):
        lines = output_lines(self.page, 100, 175)

        self.assertGreater(len(lines), 1)
        for x0, _, text in lines:
            self.assertAlmostEqual(x0, 80, delta=1.5, msg=text)

    def test_centered_block_stays_verbatim_and_centered(self):
        self.assertNotIn("Jane Doe", " ".join(self.translator.sources))
        lines = output_lines(self.page, 280, 340)

        self.assertEqual([text for _, _, text in lines], CENTERED_LINES)
        for x0, x1, text in lines:
            self.assertAlmostEqual((x0 + x1) / 2, PAGE_WIDTH / 2, delta=2.0, msg=text)


if __name__ == "__main__":
    unittest.main()
