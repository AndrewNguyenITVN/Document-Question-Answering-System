import io
import re
import unittest

import numpy as np
import pymupdf
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfinterp import PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser

from utils.converter import FIXED_LAYOUT_CLASS, TranslateConverter
from utils.pdfinterp import PDFPageInterpreterEx

PAGE_RECT = pymupdf.Rect(0, 0, 595, 842)
# Placed in the right column and scaled by 0.5, like a two-column paper figure.
FIGURE_PLACEMENT = pymupdf.Rect(320, 100, 520, 250)
FORMULA_LAYOUT_CLASS = 0
TEXT_LAYOUT_CLASS = 1


class RecordingTranslator:
    lang_in = "en"
    lang_out = "vi"

    def __init__(self):
        self.sources = []

    def translate(self, text):
        self.sources.append(text)
        return text


def draw_figure(page: pymupdf.Page, scale: float = 1.0, origin=(0.0, 0.0)) -> None:
    def at(x, y):
        return (origin[0] + x * scale, origin[1] + y * scale)

    size = 18 * scale
    page.insert_text(at(30, 280), "5", fontsize=size)
    page.insert_text(at(110, 280), "10", fontsize=size)
    page.insert_text(at(360, 280), "30", fontsize=size)
    page.insert_text(at(260, 120), "chunk:256", fontsize=size)
    page.insert_text(at(20, 200), "Recall@k", fontsize=size, rotate=90)

    frame = page.new_shape()
    frame.draw_line(at(50, 40), at(380, 40))
    frame.finish(color=(0, 0, 0), width=1, closePath=False)
    frame.commit()

    separator = page.new_shape()
    separator.draw_line(at(50, 230), at(380, 230))
    separator.finish(color=(0, 0, 0), width=1, dashes="[6 3] 0", closePath=False)
    separator.commit()

    series = page.new_shape()
    series.draw_polyline([at(60, 240), at(200, 150), at(370, 60)])
    series.finish(color=(0.6, 0.4, 0.8), width=2, dashes="[4 2] 0", closePath=False)
    series.commit()


def build_form_figure_pdf() -> pymupdf.Document:
    figure_doc = pymupdf.open()
    draw_figure(figure_doc.new_page(width=400, height=300))

    source = pymupdf.open()
    page = source.new_page(width=PAGE_RECT.width, height=PAGE_RECT.height)
    page.show_pdf_page(FIGURE_PLACEMENT, figure_doc, 0)
    # PyMuPDF writes this wrapper form without trailing whitespace, and pdfminer
    # drops a final operator that is not terminated.
    outer_form_xref = next(
        xobject[0] for xobject in page.get_xobjects() if xobject[1] == "fzFrm0"
    )
    source.update_stream(outer_form_xref, b"/fullpage Do\n")
    return pymupdf.open(stream=source.tobytes())


def build_page_level_figure_pdf() -> pymupdf.Document:
    source = pymupdf.open()
    page = source.new_page(width=PAGE_RECT.width, height=PAGE_RECT.height)
    draw_figure(page, scale=0.5, origin=(FIGURE_PLACEMENT.x0, FIGURE_PLACEMENT.y0))
    return pymupdf.open(stream=source.tobytes())


def uniform_layout(layout_class: int) -> np.ndarray:
    return np.full((int(PAGE_RECT.height), int(PAGE_RECT.width)), layout_class, dtype=float)


def rebuild_page(source: pymupdf.Document, layout: np.ndarray):
    """Run one page through the converter, as high_level.translate_patch does."""
    output = pymupdf.open(stream=source.tobytes())
    translator = RecordingTranslator()
    resource_manager = PDFResourceManager()
    device = TranslateConverter(
        resource_manager,
        translator_instance=translator,
        thread=1,
        layout={0: layout},
        noto_name="noto",
        noto=pymupdf.Font("helv"),
    )
    obj_patch: dict[int, str] = {}
    interpreter = PDFPageInterpreterEx(resource_manager, device, obj_patch)
    document = PDFDocument(PDFParser(io.BytesIO(source.tobytes())))
    page = next(PDFPage.create_pages(document))
    page.pageno = 0
    page.page_xref = output.get_new_xref()
    output.update_object(page.page_xref, "<<>>")
    output.update_stream(page.page_xref, b"")
    output[0].set_contents(page.page_xref)
    interpreter.process_page(page)
    device.close()
    for xref, operators in obj_patch.items():
        output.update_stream(xref, operators.encode())
    return pymupdf.open(stream=output.tobytes()), obj_patch, translator


def glyph_boxes(page: pymupdf.Page) -> list[tuple[str, tuple[float, ...]]]:
    glyphs = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                for char in span["chars"]:
                    glyphs.append((char["c"], tuple(char["bbox"])))
    return sorted(glyphs, key=lambda glyph: (glyph[1][0], glyph[1][1], glyph[0]))


def form_xrefs(document: pymupdf.Document) -> set[int]:
    return {xobject[0] for xobject in document[0].get_xobjects()}


class FigureAssertions(unittest.TestCase):
    source: pymupdf.Document
    output: pymupdf.Document

    def assert_glyphs_unchanged(self):
        expected = glyph_boxes(self.source[0])
        actual = glyph_boxes(self.output[0])

        self.assertGreater(len(expected), 0)
        self.assertEqual(
            [glyph[0] for glyph in actual],
            [glyph[0] for glyph in expected],
        )
        for (char, expected_box), (_, actual_box) in zip(expected, actual):
            for expected_edge, actual_edge in zip(expected_box, actual_box):
                self.assertAlmostEqual(actual_edge, expected_edge, delta=0.5, msg=char)

    def assert_drawings_unchanged(self, compare_dashes: bool = True):
        def signature(drawing):
            rect = drawing["rect"]
            dashes = re.sub(r"\s+", "", drawing.get("dashes") or "")
            return (
                round(rect.x0, 1),
                round(rect.y0, 1),
                round(rect.x1, 1),
                round(rect.y1, 1),
                dashes if compare_dashes else "",
            )

        expected = sorted(signature(item) for item in self.source[0].get_drawings())
        actual = sorted(signature(item) for item in self.output[0].get_drawings())

        self.assertGreater(len(expected), 0)
        self.assertEqual(actual, expected)


class FormFigureInFixedRegionTest(FigureAssertions):
    @classmethod
    def setUpClass(cls):
        cls.source = build_form_figure_pdf()
        cls.output, cls.obj_patch, cls.translator = rebuild_page(
            cls.source, uniform_layout(FIXED_LAYOUT_CLASS)
        )

    def test_glyphs_stay_in_place(self):
        self.assert_glyphs_unchanged()

    def test_drawings_stay_in_place(self):
        self.assert_drawings_unchanged()

    def test_form_streams_are_left_untouched(self):
        self.assertFalse(form_xrefs(self.source) & set(self.obj_patch))

    def test_nothing_is_sent_to_the_translator(self):
        self.assertEqual(self.translator.sources, [])


class PageLevelFigureInFixedRegionTest(FigureAssertions):
    @classmethod
    def setUpClass(cls):
        cls.source = build_page_level_figure_pdf()
        cls.output, cls.obj_patch, cls.translator = rebuild_page(
            cls.source, uniform_layout(FIXED_LAYOUT_CLASS)
        )

    def test_glyphs_stay_in_place(self):
        self.assert_glyphs_unchanged()

    def test_lines_keep_position_and_dash_pattern(self):
        self.assert_drawings_unchanged()

    def test_nothing_is_sent_to_the_translator(self):
        self.assertEqual(self.translator.sources, [])


class FormFigureInFormulaRegionTest(FigureAssertions):
    """Forms that are patched must still measure margins against the page."""

    @classmethod
    def setUpClass(cls):
        cls.source = build_form_figure_pdf()
        cls.output, cls.obj_patch, cls.translator = rebuild_page(
            cls.source, uniform_layout(FORMULA_LAYOUT_CLASS)
        )
        cls.operators = " ".join(cls.obj_patch.values())

    def test_glyphs_stay_in_place(self):
        self.assert_glyphs_unchanged()

    def test_black_rule_stays_in_place(self):
        self.assert_drawings_unchanged(compare_dashes=False)

    def test_dash_pattern_is_written_as_a_valid_pdf_array(self):
        self.assertNotRegex(self.operators, r"\[[^\]]*,[^\]]*\]\s*\S+\s+d\b")
        self.assertRegex(
            self.operators,
            r"\[\s*4(?:\.0+)?\s+2(?:\.0+)?\s*\]\s*0(?:\.0+)?\s+d\b",
        )


class FormTextOutsideFixedRegionTest(unittest.TestCase):
    def test_form_with_page_text_is_still_translated(self):
        source = build_form_figure_pdf()
        _, obj_patch, translator = rebuild_page(source, uniform_layout(TEXT_LAYOUT_CLASS))

        self.assertTrue(form_xrefs(source) & set(obj_patch))
        self.assertIn("chunk:256", " ".join(translator.sources))

    def test_form_mostly_inside_a_figure_keeps_labels_past_the_box_edge(self):
        source = build_form_figure_pdf()
        layout = uniform_layout(FIXED_LAYOUT_CLASS)
        # Everything right of x=505 falls outside the detected figure box.
        layout[:, 505:] = TEXT_LAYOUT_CLASS
        output, _, translator = rebuild_page(source, layout)

        self.assertEqual(translator.sources, [])
        self.assertEqual(
            [glyph[0] for glyph in glyph_boxes(output[0])],
            [glyph[0] for glyph in glyph_boxes(source[0])],
        )


if __name__ == "__main__":
    unittest.main()
