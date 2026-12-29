import concurrent.futures
import logging
import re
import unicodedata
from enum import Enum
from string import Template
from typing import Dict

import numpy as np
from pdfminer.converter import PDFConverter
from pdfminer.layout import LTChar, LTFigure, LTLine, LTPage
from pdfminer.pdffont import PDFCIDFont, PDFUnicodeNotDefined
from pdfminer.pdfinterp import PDFGraphicState, PDFResourceManager
from pdfminer.pdftypes import resolve1
from pdfminer.utils import apply_matrix_pt, mult_matrix
from pymupdf import Font
from tenacity import retry, wait_fixed

from services.translator import (
    BingTranslator,
    GoogleTranslator,
    BaseTranslator,
)

log = logging.getLogger(__name__)
_FORMULA_FONT_PATTERN = re.compile(
    r"(CM[^R]|MS.M|XY|MT|BL|RM|EU|LA|RS|LINE|LCIRCLE|TeX-|rsfs|txsy|wasy|stmary|.*Mono|.*Code|.*Sym|.*Math)"
)


def is_formula_font(font: str) -> bool:
    """Detect math/code fonts without treating ordinary italic prose as formulas."""
    return bool(_FORMULA_FONT_PATTERN.match(font))


# Layout value for regions whose text must stay exactly where the source put it.
# -1 is already taken: receive_layout uses it for "no previous character".
FIXED_LAYOUT_CLASS = -2
# A form whose text is mostly inside such a region is a figure, not page content.
FIXED_FIGURE_CHAR_RATIO = 0.5


# Medi is the bold cut of Nimbus; Medium is not bold. Libertine and Biolinum mark
# bold with a trailing B, and TeX fonts use bx/sx in the family name.
_BOLD_FONT_PATTERN = re.compile(
    r"bold|black|heavy|demi|medi(?:ital)?$|^(?:cm|sf)\w*(?:bx|sx)|^lin(?:libertine|biolinum)\w*tbi?$",
    re.IGNORECASE,
)
_FORCE_BOLD_FLAG = 1 << 18
BOLD_BLOCK_CHAR_RATIO = 0.9


def is_bold_font_name(font_name: str) -> bool:
    return bool(_BOLD_FONT_PATTERN.search(font_name.split("+")[-1]))


def is_bold_font(font_name: str, font) -> bool:
    """Detect bold from the name, then from the embedded font descriptor."""
    if is_bold_font_name(font_name):
        return True
    descriptor = getattr(font, "descriptor", None) or {}
    try:
        weight = resolve1(descriptor.get("FontWeight", 0)) or 0
        flags = resolve1(descriptor.get("Flags", 0)) or 0
        return weight >= 600 or bool(int(flags) & _FORCE_BOLD_FLAG)
    except (TypeError, ValueError):
        return False


class PDFConverterEx(PDFConverter):
    def __init__(
        self,
        rsrcmgr: PDFResourceManager,
    ) -> None:
        PDFConverter.__init__(self, rsrcmgr, None, "utf-8", 1, None)

    def begin_page(self, page, ctm) -> None:
        (x0, y0, x1, y1) = page.cropbox
        (x0, y0) = apply_matrix_pt(ctm, (x0, y0))
        (x1, y1) = apply_matrix_pt(ctm, (x1, y1))
        mediabox = (0, 0, abs(x0 - x1), abs(y0 - y1))
        self.cur_item = LTPage(page.pageno, mediabox)
        # Figures reuse receive_layout with an LTFigure, whose size is the figure's
        # own while its glyphs stay in page coordinates. Margins and centering
        # must therefore always be measured against the page.
        self.page_width, self.page_height = mediabox[2], mediabox[3]

    def end_page(self, page):
        return self.receive_layout(self.cur_item)

    def begin_figure(self, name, bbox, matrix) -> None:
        self._stack.append(self.cur_item)
        self.cur_item = LTFigure(name, bbox, mult_matrix(matrix, self.ctm))
        self.cur_item.pageid = self._stack[-1].pageid

    def end_figure(self, _: str) -> None:
        fig = self.cur_item
        assert isinstance(self.cur_item, LTFigure), str(type(self.cur_item))
        self.cur_item = self._stack.pop()
        self.cur_item.add(fig)
        if self.keeps_source_figure(fig):
            return None
        return self.receive_layout(fig)

    def keeps_source_figure(self, figure: LTFigure) -> bool:
        """Whether a form XObject should keep its original content stream."""
        return False

    def render_char(
        self,
        matrix,
        font,
        fontsize: float,
        scaling: float,
        rise: float,
        cid: int,
        ncs,
        graphicstate: PDFGraphicState,
    ) -> float:
        try:
            text = font.to_unichr(cid)
            assert isinstance(text, str), str(type(text))
        except PDFUnicodeNotDefined:
            text = self.handle_undefined_char(font, cid)
        textwidth = font.char_width(cid)
        textdisp = font.char_disp(cid)
        item = LTChar(
            matrix,
            font,
            fontsize,
            scaling,
            rise,
            text,
            textwidth,
            textdisp,
            ncs,
            graphicstate,
        )
        self.cur_item.add(item)
        item.cid = cid
        item.source_fontsize = fontsize
        item.source_scaling = scaling
        item.source_rise = rise
        item.font = font
        return item.adv


class Paragraph:
    def __init__(self, y, x, x0, x1, y0, y1, size, brk, fixed=False):
        self.y: float = y  
        self.x: float = x  
        self.x0: float = x0  
        self.x1: float = x1  
        self.y0: float = y0  
        self.y1: float = y1  
        self.size: float = size  
        self.brk: bool = brk  
        self.fixed: bool = fixed
        self.text_chars: int = 0
        self.bold_chars: int = 0
        # Horizontal extent of each source line, as [x0, x1].
        self.lines: list[list[float]] = []

    @property
    def is_bold(self) -> bool:
        """True for a block that is bold throughout, not for bold words in it."""
        return (
            self.text_chars > 0
            and self.bold_chars >= BOLD_BLOCK_CHAR_RATIO * self.text_chars
        )


def box_is_centered(paragraph: Paragraph, page_width: float) -> bool:
    block_center = (paragraph.x0 + paragraph.x1) / 2
    return abs(block_center - page_width / 2) <= max(paragraph.size, 5.0)


def is_centered_block(paragraph: Paragraph, page_width: float) -> bool:
    """Whether the source lines are centered, not merely the block's box.

    A left-aligned or justified block inside a box at the middle of the page
    has a centered box too. Its lines share a left or right edge, while
    centered lines differ at both edges and share a center.
    """
    if not box_is_centered(paragraph, page_width):
        return False
    source_lines = paragraph.lines or [[paragraph.x0, paragraph.x1]]
    if len(source_lines) < 2:
        return True
    tolerance = max(paragraph.size, 5.0)
    # Aligned edges coincide to within rounding; centered lines of nearly
    # equal width still differ by a few points.
    edge_tolerance = max(1.0, 0.1 * paragraph.size)
    left_edges = [line[0] for line in source_lines]
    right_edges = [line[1] for line in source_lines]
    if max(left_edges) - min(left_edges) <= edge_tolerance:
        return False
    if max(right_edges) - min(right_edges) <= edge_tolerance:
        return False
    block_center = (paragraph.x0 + paragraph.x1) / 2
    return all(
        abs((x0 + x1) / 2 - block_center) <= tolerance for x0, x1 in source_lines
    )


def visual_block_order(paragraphs: list[Paragraph]) -> list[int]:
    """Return a stable top-to-bottom order independent of PDF stream order."""
    return sorted(
        range(len(paragraphs)),
        key=lambda paragraph_id: (
            -paragraphs[paragraph_id].y1,
            paragraphs[paragraph_id].x0,
            paragraph_id,
        ),
    )


def detect_page_title_id(
    paragraphs: list[Paragraph],
    page_width: float,
    page_height: float,
) -> int | None:
    """Identify the main title near the top without relying on line count."""
    candidates: list[int] = []
    for paragraph_id, paragraph in enumerate(paragraphs):
        if paragraph.fixed:
            continue
        if len(paragraph.lines) > 1 and not is_centered_block(paragraph, page_width):
            continue
        width = paragraph.x1 - paragraph.x0
        height = paragraph.y1 - paragraph.y0
        block_center = (paragraph.x0 + paragraph.x1) / 2
        if width < 0.25 * page_width:
            continue
        if height > 0.16 * page_height:
            continue
        if paragraph.y1 < 0.72 * page_height:
            continue
        if abs(block_center - page_width / 2) > max(
            2 * paragraph.size,
            0.08 * page_width,
        ):
            continue
        candidates.append(paragraph_id)

    if not candidates:
        return None
    return max(
        candidates,
        key=lambda paragraph_id: (
            paragraphs[paragraph_id].size,
            paragraphs[paragraph_id].x1 - paragraphs[paragraph_id].x0,
            paragraphs[paragraph_id].y1,
        ),
    )


def horizontal_overlap_ratio(
    left_x0: float,
    left_x1: float,
    right_x0: float,
    right_x1: float,
) -> float:
    """Measure overlap against the narrower block, as a value from zero to one."""
    left_width = max(left_x1 - left_x0, 1.0)
    right_width = max(right_x1 - right_x0, 1.0)
    overlap = max(0.0, min(left_x1, right_x1) - max(left_x0, right_x0))
    return overlap / min(left_width, right_width)


def collision_avoidance_shift(
    x0: float,
    x1: float,
    baseline_y: float,
    font_size: float,
    source_top_y: float,
    rendered_regions: list[tuple[float, float, float, float, float]],
) -> float:
    """Return the downward shift needed to clear already-rendered blocks above."""
    current_top = baseline_y + 0.25 * font_size
    required_shift = 0.0
    for (
        region_x0,
        region_x1,
        region_bottom,
        region_font_size,
        region_source_bottom,
    ) in rendered_regions:
        # Side notes, rotated labels and other tall regions can have a high y1
        # while extending below the current block. They are not blocks "above"
        # and must not push an entire column toward the page footer.
        if region_source_bottom < source_top_y - 0.25 * font_size:
            continue
        if horizontal_overlap_ratio(x0, x1, region_x0, region_x1) < 0.3:
            continue
        gap = max(1.5, 0.15 * min(font_size, region_font_size))
        required_shift = max(
            required_shift,
            current_top - (region_bottom - gap),
        )
    return max(0.0, required_shift)


# fmt: off
class TranslateConverter(PDFConverterEx):
    def __init__(
        self,
        rsrcmgr,
        translator_instance: BaseTranslator,
        vfont: str = None,
        vchar: str = None,
        thread: int = 0,
        layout={},
        noto_name: str = "",
        noto: Font = None,
        noto_bold_name: str = "",
        noto_bold: Font = None,
    ) -> None:
        super().__init__(rsrcmgr)
        self.vfont = vfont
        self.vchar = vchar
        self.thread = thread
        self.layout = layout
        self.noto_name = noto_name
        self.noto = noto
        self.noto_bold_name = noto_bold_name
        self.noto_bold = noto_bold
        self.translator = translator_instance

    def is_fixed_point(self, x: float, y: float) -> bool:
        layout = self.layout[self.cur_item.pageid]
        h, w = layout.shape
        cx, cy = np.clip(int(x), 0, w - 1), np.clip(int(y), 0, h - 1)
        return layout[cy, cx] == FIXED_LAYOUT_CLASS

    def keeps_source_figure(self, figure: LTFigure) -> bool:
        chars = [item for item in figure if isinstance(item, LTChar)]
        if not chars:
            return True
        fixed_chars = sum(self.is_fixed_point(char.x0, char.y0) for char in chars)
        return fixed_chars >= FIXED_FIGURE_CHAR_RATIO * len(chars)

    def receive_layout(self, ltpage: LTPage):
        sstk: list[str] = []
        pstk: list[Paragraph] = []
        vbkt: int = 0
        vstk: list[LTChar] = []
        vlstk: list[LTLine] = []
        vfix: float = 0
        var: list[list[LTChar]] = []
        varl: list[list[LTLine]] = []
        varf: list[float] = []
        vlen: list[float] = []
        lstk: list[LTLine] = []
        xt: LTChar = None
        xt_cls: int = -1
        vmax: float = ltpage.width / 4
        ops: str = ""

        def vflag(font: str, char: str):
            if isinstance(font, bytes):
                try:
                    font = font.decode('utf-8')
                except UnicodeDecodeError:
                    font = ""
            font = font.split("+")[-1]
            if re.match(r"\(cid:", char):
                return True
            if self.vfont:
                if re.match(self.vfont, font):
                    return True
            else:
                if is_formula_font(font):
                    return True
            if self.vchar:
                if re.match(self.vchar, char):
                    return True
            else:
                if (
                    char
                    and char != " "
                    and (
                        unicodedata.category(char[0])
                        in ["Lm", "Mn", "Sk", "Sm", "Zl", "Zp", "Zs"]
                        or ord(char[0]) in range(0x370, 0x400)
                    )
                ):
                    return True
            return False

        for child in ltpage:
            if isinstance(child, LTChar):
                cur_v = False
                layout = self.layout[ltpage.pageid]
                h, w = layout.shape
                cx, cy = np.clip(int(child.x0), 0, w - 1), np.clip(int(child.y0), 0, h - 1)
                cls = layout[cy, cx]
                if child.get_text() == "•" and cls != FIXED_LAYOUT_CLASS:
                    cls = 0
                if (
                    cls == 0
                    or cls == FIXED_LAYOUT_CLASS
                    or (cls == xt_cls and len(sstk[-1].strip()) > 1 and child.size < pstk[-1].size * 0.79)
                    or vflag(child.fontname, child.get_text())
                    or (child.matrix[0] == 0 and child.matrix[3] == 0)
                ):
                    cur_v = True
                if not cur_v:
                    if vstk and child.get_text() == "(":
                        cur_v = True
                        vbkt += 1
                    if vbkt and child.get_text() == ")":
                        cur_v = True
                        vbkt -= 1
                if (
                    not cur_v
                    or cls != xt_cls
                    or (sstk[-1] != "" and abs(child.x0 - xt.x0) > vmax)
                ):
                    if vstk:
                        if (
                            not cur_v
                            and cls == xt_cls
                            and child.x0 > max([vch.x0 for vch in vstk])
                        ):
                            vfix = vstk[0].y0 - child.y0
                        if sstk[-1] == "":
                            xt_cls = -1
                        sstk[-1] += f"{{v{len(var)}}}"
                        var.append(vstk)
                        varl.append(vlstk)
                        varf.append(vfix)
                        vstk = []
                        vlstk = []
                        vfix = 0
                if not vstk:
                    if cls == xt_cls:
                        if child.x0 > xt.x1 + 1:
                            sstk[-1] += " "
                        elif child.x1 < xt.x0:
                            sstk[-1] += "\n"
                            pstk[-1].brk = True
                    else:
                        sstk.append("")
                        pstk.append(Paragraph(child.y0, child.x0, child.x0, child.x0, child.y0, child.y1, child.size, False, cls == FIXED_LAYOUT_CLASS))
                if not cur_v:
                    if (
                        child.size > pstk[-1].size
                        or len(sstk[-1].strip()) == 1
                    ) and child.get_text() != " ":
                        pstk[-1].y -= child.size - pstk[-1].size
                        pstk[-1].size = child.size
                    sstk[-1] += child.get_text()
                    if not child.get_text().isspace():
                        pstk[-1].text_chars += 1
                        if is_bold_font(child.fontname, child.font):
                            pstk[-1].bold_chars += 1
                else:
                    if (
                        not vstk
                        and cls == xt_cls
                        and child.x0 > xt.x0
                    ):
                        vfix = child.y0 - xt.y0
                    vstk.append(child)
                # The same test as the line break above: a glyph ending before the
                # previous one starts begins a new source line.
                if not pstk[-1].lines or child.x1 < xt.x0:
                    pstk[-1].lines.append([child.x0, child.x1])
                else:
                    pstk[-1].lines[-1][0] = min(pstk[-1].lines[-1][0], child.x0)
                    pstk[-1].lines[-1][1] = max(pstk[-1].lines[-1][1], child.x1)
                pstk[-1].x0 = min(pstk[-1].x0, child.x0)
                pstk[-1].x1 = max(pstk[-1].x1, child.x1)
                pstk[-1].y0 = min(pstk[-1].y0, child.y0)
                pstk[-1].y1 = max(pstk[-1].y1, child.y1)
                xt = child
                xt_cls = cls
            elif isinstance(child, LTFigure):   
                pass
            elif isinstance(child, LTLine):         
                layout = self.layout[ltpage.pageid]
                h, w = layout.shape
                cx, cy = np.clip(int(child.x0), 0, w - 1), np.clip(int(child.y0), 0, h - 1)
                cls = layout[cy, cx]
                if vstk and cls == xt_cls:      
                    vlstk.append(child)
                else:                           
                    lstk.append(child)
            else:
                pass
        if vstk:
            sstk[-1] += f"{{v{len(var)}}}"
            var.append(vstk)
            varl.append(vlstk)
            varf.append(vfix)
        log.debug("\n==========[VSTACK]==========\n")
        for id, v in enumerate(var):  
            l = max([vch.x1 for vch in v]) - v[0].x0
            log.debug(f'< {l:.1f} {v[0].x0:.1f} {v[0].y0:.1f} {v[0].cid} {v[0].fontname} {len(varl[id])} > v{id} = {"".join([ch.get_text() for ch in v])}')
            vlen.append(l)

        page_title_id = detect_page_title_id(pstk, self.page_width, self.page_height)
        centered_ids = {
            paragraph_id
            for paragraph_id, paragraph in enumerate(pstk)
            if is_centered_block(paragraph, self.page_width)
        }

        # Physical PDF lines are not always semantic lines. A title split across
        # source lines is still one sentence; joining it with spaces prevents
        # translation engines from silently concatenating the line-ending and
        # line-start words. Preserve line breaks only for author metadata.
        for paragraph_id, source_text in enumerate(sstk):
            if paragraph_id == page_title_id or paragraph_id not in centered_ids:
                source_text = re.sub(r"-\s*\n\s*", "", source_text)
                source_text = re.sub(r"\s*\n\s*", " ", source_text)
            sstk[paragraph_id] = source_text

        @retry(wait=wait_fixed(1))
        def worker(s: str):
            if not s or s.isspace():
                return s
            try:
                new = self.translator.translate(s)
                return new
            except BaseException as e:
                if log.isEnabledFor(logging.DEBUG):
                    log.exception(e)
                else:
                    log.exception(e, exc_info=False)
                raise e
        # Author/affiliation blocks should remain verbatim. Translating a name or
        # email both corrupts the metadata and commonly destroys its line layout.
        # A multi-line page title is deliberately excluded: older logic treated
        # every short centered multi-line block as metadata and skipped its
        # translation entirely.
        metadata_ids = {
            paragraph_id
            for paragraph_id, source_text in enumerate(sstk)
            if paragraph_id != page_title_id
            and "\n" in source_text
            and (
                re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b", source_text)
                or (paragraph_id in centered_ids and len(source_text) <= 300)
            )
        }
        translation_ids = [
            paragraph_id
            for paragraph_id in range(len(sstk))
            if paragraph_id not in metadata_ids
            and not pstk[paragraph_id].fixed
        ]
        translation_sources = [sstk[paragraph_id] for paragraph_id in translation_ids]
        translate_many = getattr(self.translator, "translate_many", None)
        if callable(translate_many):
            translated_sources = translate_many(translation_sources)
        else:
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=self.thread
            ) as executor:
                translated_sources = list(executor.map(worker, translation_sources))
        news = list(sstk)
        for paragraph_id, translated_text in zip(translation_ids, translated_sources):
            news[paragraph_id] = translated_text
        for paragraph_id in sorted(metadata_ids):
            log.info("PDF_METADATA_PRESERVED block=%s", paragraph_id)

        def raw_string(fcur: str, cstk: str):
            if fcur == self.noto_name:
                return "".join(["%04x" % self.noto.has_glyph(ord(c)) for c in cstk])
            elif fcur == self.noto_bold_name:
                return "".join(["%04x" % self.noto_bold.has_glyph(ord(c)) for c in cstk])
            elif isinstance(self.fontmap[fcur], PDFCIDFont):  
                return "".join(["%04x" % ord(c) for c in cstk])
            else:
                return "".join(["%02x" % ord(c) for c in cstk])

        LANG_LINEHEIGHT_MAP = {
            "zh-cn": 1.4, "vi": 1.2, "zh-tw": 1.4, "zh-hans": 1.4, "zh-hant": 1.4, "zh": 1.4,
            "ja": 1.1, "ko": 1.2, "en": 1.2, "ar": 1.0, "ru": 0.8, "uk": 0.8, "ta": 0.8
        }
        output_language = self.translator.lang_out.lower()
        default_line_height = LANG_LINEHEIGHT_MAP.get(output_language, 1.1)
        is_cjk_language = output_language.split("-", 1)[0] in {"zh", "ja", "ko"}
        _x, _y = 0, 0
        ops_list = []
        rendered_regions: list[tuple[float, float, float, float, float]] = []

        def column_right_edge(paragraph_id: int) -> float:
            current = pstk[paragraph_id]
            midpoint = self.page_width / 2
            in_left_column = (current.x0 + current.x1) / 2 < midpoint
            candidates: list[float] = []
            for paragraph in pstk:
                width = paragraph.x1 - paragraph.x0
                if width < 0.2 * self.page_width:
                    continue
                if in_left_column:
                    if paragraph.x0 < midpoint and paragraph.x1 <= midpoint + 10:
                        candidates.append(paragraph.x1)
                elif paragraph.x0 >= midpoint - 10:
                    candidates.append(paragraph.x1)
            edge = max(candidates, default=current.x1)
            if in_left_column:
                edge = min(edge, midpoint - max(6.0, 0.01 * self.page_width))
            return edge

        def has_visual_block_below(paragraph_id: int) -> bool:
            current = pstk[paragraph_id]
            current_width = max(current.x1 - current.x0, 1.0)
            for candidate_id, candidate in enumerate(pstk):
                if candidate_id == paragraph_id:
                    continue
                candidate_width = max(candidate.x1 - candidate.x0, 1.0)
                overlap = max(
                    0.0,
                    min(current.x1, candidate.x1) - max(current.x0, candidate.x0),
                )
                if overlap < 0.3 * min(current_width, candidate_width):
                    continue
                if candidate.y1 <= current.y0:
                    return True
            return False

        def gen_op_txt(font, size, x, y, rtxt):
            return f"/{font} {size:f} Tf 1 0 0 1 {x:f} {y:f} Tm [<{rtxt}>] TJ "

        def gen_op_txt_matrix(font, size, matrix, rtxt):
            a, b, c, d, e, f = matrix
            return (
                f"/{font} {size:f} Tf {a:f} {b:f} {c:f} {d:f} "
                f"{e:f} {f:f} Tm [<{rtxt}>] TJ "
            )

        def gen_op_fixed_char(char):
            # The glyph's full source matrix preserves rotation, skew and scale.
            a, b, c, d, e, f = char.matrix
            matrix = (
                a * char.source_scaling,
                b * char.source_scaling,
                c,
                d,
                e + c * char.source_rise,
                f + d * char.source_rise,
            )
            font = self.fontid[char.font]
            return gen_op_txt_matrix(
                font,
                char.source_fontsize,
                matrix,
                raw_string(font, chr(char.cid)),
            )

        def gen_op_line(x, y, xlen, ylen, linewidth):
            return f"ET q 1 0 0 1 {x:f} {y:f} cm [] 0 d 0 J {linewidth:f} w 0 0 m {xlen:f} {ylen:f} l S Q BT "

        def select_font(ch: str, bold: bool) -> str:
            latin_font = "tibo" if bold else "tiro"
            try:
                if self.fontmap[latin_font].to_unichr(ord(ch)) == ch:
                    return latin_font
            except Exception:
                pass
            if bold and self.noto_bold.has_glyph(ord(ch)):
                return self.noto_bold_name
            return self.noto_name

        def char_advance(font_name: str, ch: str, font_size: float) -> float:
            if font_name == self.noto_name:
                return self.noto.char_lengths(ch, font_size)[0]
            if font_name == self.noto_bold_name:
                return self.noto_bold.char_lengths(ch, font_size)[0]
            return self.fontmap[font_name].char_width(ord(ch)) * font_size

        def text_advance(text: str, font_size: float, bold: bool = False) -> float:
            """Measure translated text, including protected formula placeholders."""
            width = 0.0
            ptr = 0
            while ptr < len(text):
                placeholder = re.match(r"\{\s*v([\d\s]+)\}", text[ptr:], re.IGNORECASE)
                if placeholder:
                    ptr += len(placeholder.group(0))
                    try:
                        width += vlen[int(placeholder.group(1).replace(" ", ""))]
                    except (ValueError, IndexError):
                        pass
                    continue

                ch = text[ptr]
                width += char_advance(select_font(ch, bold), ch, font_size)
                ptr += 1
            return width

        def is_cjk_character(char: str) -> bool:
            if not char:
                return False
            codepoint = ord(char[0])
            return (
                0x3040 <= codepoint <= 0x30FF
                or 0x3400 <= codepoint <= 0x4DBF
                or 0x4E00 <= codepoint <= 0x9FFF
                or 0xAC00 <= codepoint <= 0xD7AF
                or 0xF900 <= codepoint <= 0xFAFF
                or 0xFF66 <= codepoint <= 0xFF9F
            )

        def estimated_wrapped_lines(
            text: str,
            font_size: float,
            width: float,
            bold: bool = False,
        ) -> int:
            line_count = 0
            for explicit_line in re.split(r"\r?\n", text):
                line_count += 1
                used_width = 0.0
                for token in re.findall(r"\S+\s*", explicit_line):
                    token_width = text_advance(token, font_size, bold)
                    if used_width > 0 and used_width + token_width > width:
                        line_count += 1
                        used_width = text_advance(token.lstrip(), font_size, bold)
                    else:
                        used_width += token_width
                    if used_width > width:
                        extra_lines = int(used_width // width)
                        line_count += extra_lines
                        used_width %= width
            return max(line_count, 1)

        # PDF content streams are not guaranteed to list blocks in visual order.
        # Rendering top-to-bottom lets every expanded block reserve space before
        # blocks below it are positioned, even when their source IDs are reversed.
        for id in visual_block_order(pstk):
            if pstk[id].fixed:
                # Graphics around this text stay put, so the text must never go
                # through wrapping, centering, collision shifts or shrinking.
                for placeholder in re.finditer(r"\{v(\d+)\}", sstk[id]):
                    for vch in var[int(placeholder.group(1))]:
                        ops_list.append(gen_op_fixed_char(vch))
                continue
            new = news[id]
            x: float = pstk[id].x
            y: float = pstk[id].y
            x0: float = pstk[id].x0
            x1: float = pstk[id].x1
            height: float = pstk[id].y1 - pstk[id].y0
            size: float = pstk[id].size
            brk: bool = pstk[id].brk
            block_bold: bool = pstk[id].is_bold and self.noto_bold is not None
            cstk: str = ""
            fcur: str = None
            lidx = 0
            tx = x
            fcur_ = fcur
            ptr = 0
            centered = id in centered_ids
            if centered:
                # Centering shifts each line by its measured width, so every line
                # must be measured from the block's left edge, the first included.
                x = tx = x0
            source_text = sstk[id].strip()
            is_heading = id == page_title_id or bool(
                re.match(
                    r"^(?:\d+(?:\.\d+)*\s+\S|Abstract\b|References\b|Acknowledg(?:e)?ments?\b)",
                    source_text,
                    re.IGNORECASE,
                )
            ) or (
                centered
                and "\n" not in source_text
                and 15 <= len(source_text) <= 250
            )
            if is_heading and not centered:
                expanded_x1 = column_right_edge(id)
                if expanded_x1 > x1:
                    log.info(
                        "PDF_HEADING_COLUMN_WIDTH block=%s from=%.1f to=%.1f",
                        id,
                        x1 - x0,
                        expanded_x1 - x0,
                    )
                    x1 = expanded_x1
            page_margin = max(3.0, 0.005 * self.page_width)
            x0 = max(page_margin, x0)
            x1 = min(self.page_width - page_margin, max(x0 + 1.0, x1))
            top_shift = collision_avoidance_shift(
                x0,
                x1,
                y,
                size,
                pstk[id].y1,
                rendered_regions,
            )
            if top_shift > 0:
                y -= top_shift
                log.info(
                    "PDF_TEXT_COLLISION_SHIFT block=%s shift=%.2f",
                    id,
                    top_shift,
                )
            is_terminal_body = (
                not is_heading
                and not centered
                and brk
                and x1 - x0 >= 0.2 * self.page_width
                and not has_visual_block_below(id)
            )
            if is_terminal_body:
                bottom_guard = max(36.0, 0.055 * self.page_height)
                terminal_height = max(height, y - bottom_guard)
                original_size = size
                minimum_size = max(6.0, 0.82 * original_size)
                candidate_size = original_size
                while candidate_size > minimum_size:
                    estimated_lines = estimated_wrapped_lines(
                        new,
                        candidate_size,
                        max(x1 - x0, 1.0),
                        block_bold,
                    )
                    if (
                        estimated_lines
                        * candidate_size
                        * default_line_height
                        <= terminal_height
                    ):
                        break
                    candidate_size = max(
                        minimum_size,
                        candidate_size - 0.03 * original_size,
                    )
                size = candidate_size
                height = terminal_height
                if size < original_size or height > pstk[id].y1 - pstk[id].y0:
                    log.info(
                        "PDF_TERMINAL_REFLOW block=%s size=%.2f->%.2f height=%.1f->%.1f",
                        id,
                        original_size,
                        size,
                        pstk[id].y1 - pstk[id].y0,
                        height,
                    )
            log.debug(f"< {y} {x} {x0} {x1} {size} {brk} > {sstk[id]} | {new}")

            # Titles and section headings are often a single line in the source.
            # Let translated headings use two readable lines instead of forcing
            # a long translation into the width of the original one-line title.
            if not brk:
                available_width = max(x1 - x0, 1.0)
                measured_width = text_advance(new, size, block_bold)
                if is_heading and measured_width > available_width + 0.1 * size:
                    brk = True
                    log.info("PDF_HEADING_WRAP block=%s width=%.1f", id, available_width)
                else:
                    for _ in range(3):
                        if measured_width <= available_width + 0.1 * size:
                            break
                        size = max(5.0, size * available_width / measured_width)
                        measured_width = text_advance(new, size, block_bold)
                if not brk and size < pstk[id].size:
                    log.info(
                        "PDF_TEXT_SHRINK_HORIZONTAL block=%s from=%.2f to=%.2f width=%.1f",
                        id,
                        pstk[id].size,
                        size,
                        available_width,
                    )

            ops_vals: list[dict] = []
            line_widths: dict[int, float] = {}
            word_index = 0
            justify_index = 0

            while ptr < len(new):
                if new[ptr] in "\r\n":
                    if cstk:
                        ops_vals.append({
                            "type": OpType.TEXT,
                            "font": fcur,
                            "size": size,
                            "x": tx,
                            "dy": 0,
                            "rtxt": raw_string(fcur, cstk),
                            "lidx": lidx,
                            "word_index": word_index,
                            "justify_index": justify_index,
                        })
                        cstk = ""
                    if new[ptr] == "\r" and ptr + 1 < len(new) and new[ptr + 1] == "\n":
                        ptr += 1
                    ptr += 1
                    x = x0
                    lidx += 1
                    word_index = 0
                    justify_index = 0
                    continue

                char_start = ptr
                vy_regex = re.match(
                    r"\{\s*v([\d\s]+)\}", new[ptr:], re.IGNORECASE
                )  
                mod = 0  
                force_word_break = False
                is_word_start = False
                is_justify_unit_start = False
                if vy_regex:  
                    ptr += len(vy_regex.group(0))
                    try:
                        vid = int(vy_regex.group(1).replace(" ", ""))
                        adv = vlen[vid]
                    except Exception:
                        continue  
                    if var[vid][-1].get_text() and unicodedata.category(var[vid][-1].get_text()[0]) in ["Lm", "Mn", "Sk"]:  
                        mod = var[vid][-1].width
                else:  
                    ch = new[ptr]
                    previous_char = new[char_start - 1] if char_start > 0 else ""
                    if is_cjk_language and not ch.isspace():
                        is_justify_unit_start = (
                            is_cjk_character(ch)
                            or not previous_char
                            or previous_char.isspace()
                            or is_cjk_character(previous_char)
                        )
                    if (
                        ch != " "
                        and (char_start == 0 or new[char_start - 1].isspace())
                    ):
                        is_word_start = True
                        word_match = re.match(r"[^\s{]+", new[char_start:])
                        if word_match and x > x0:
                            word_width = text_advance(word_match.group(0), size, block_bold)
                            force_word_break = x + word_width > x1 + 0.1 * size
                    fcur_ = select_font(ch, block_bold)
                    adv = char_advance(fcur_, ch, size)
                    ptr += 1
                if (
                    fcur_ != fcur
                    or vy_regex
                    or (is_word_start and x > x0)
                    or (is_justify_unit_start and x > x0)
                    or force_word_break
                    or x + adv > x1 + 0.1 * size
                ):
                    if cstk:
                        ops_vals.append({
                            "type": OpType.TEXT,
                            "font": fcur,
                            "size": size,
                            "x": tx,
                            "dy": 0,
                            "rtxt": raw_string(fcur, cstk),
                            "lidx": lidx,
                            "word_index": word_index,
                            "justify_index": justify_index,
                        })
                        cstk = ""
                if force_word_break or x + adv > x1 + 0.1 * size:
                    x = x0
                    lidx += 1
                    word_index = 0
                    justify_index = 0
                elif is_word_start and x > x0:
                    word_index += 1
                    if is_justify_unit_start:
                        justify_index += 1
                elif is_justify_unit_start and x > x0:
                    justify_index += 1
                if vy_regex:  
                    fix = 0
                    if fcur is not None:  
                        fix = varf[vid]
                    for vch in var[vid]:  
                        vc = chr(vch.cid)
                        if vch.matrix[0] == 0 and vch.matrix[3] == 0:
                            ops_vals.append({
                                "type": OpType.MATRIX_TEXT,
                                "font": self.fontid[vch.font],
                                "size": vch.source_fontsize,
                                "matrix": vch.matrix,
                                "rtxt": raw_string(self.fontid[vch.font], vc),
                            })
                        else:
                            ops_vals.append({
                                "type": OpType.TEXT,
                                "font": self.fontid[vch.font],
                                "size": vch.size,
                                "x": x + vch.x0 - var[vid][0].x0,
                                "dy": fix + vch.y0 - var[vid][0].y0,
                                "rtxt": raw_string(self.fontid[vch.font], vc),
                                "lidx": lidx,
                                "word_index": word_index,
                                "justify_index": justify_index,
                            })
                        if log.isEnabledFor(logging.DEBUG):
                            lstk.append(LTLine(0.1, (_x, _y), (x + vch.x0 - var[vid][0].x0, fix + y + vch.y0 - var[vid][0].y0)))
                            _x, _y = x + vch.x0 - var[vid][0].x0, fix + y + vch.y0 - var[vid][0].y0
                    for l in varl[vid]:  
                        if l.linewidth < 5:  
                            ops_vals.append({
                                "type": OpType.LINE,
                                "x": l.pts[0][0] + x - var[vid][0].x0,
                                "dy": l.pts[0][1] + fix - var[vid][0].y0,
                                "linewidth": l.linewidth,
                                "xlen": l.pts[1][0] - l.pts[0][0],
                                "ylen": l.pts[1][1] - l.pts[0][1],
                                "lidx": lidx,
                                "word_index": word_index,
                                "justify_index": justify_index,
                            })
                else:  
                    if not cstk:  
                        tx = x
                        if x == x0 and ch == " ":  
                            adv = 0
                        else:
                            cstk += ch
                    else:
                        cstk += ch
                adv -= mod 
                fcur = fcur_
                x += adv
                line_widths[lidx] = max(line_widths.get(lidx, 0.0), x - x0)
                if log.isEnabledFor(logging.DEBUG):
                    lstk.append(LTLine(0.1, (_x, _y), (x, y)))
                    _x, _y = x, y
            
            if cstk:
                ops_vals.append({
                    "type": OpType.TEXT,
                    "font": fcur,
                    "size": size,
                    "x": tx,
                    "dy": 0,
                    "rtxt": raw_string(fcur, cstk),
                    "lidx": lidx,
                    "word_index": word_index,
                    "justify_index": justify_index,
                })

            line_height = default_line_height
            line_count = lidx + 1
            fit_height = height
            if is_heading and line_count > 1:
                line_height = min(line_height, 1.05)
                required_heading_height = line_count * size * line_height
                readable_scale = max(
                    0.82,
                    min(1.0, 2 * size * line_height / required_heading_height),
                )
                rendered_heading_height = required_heading_height * readable_scale
                fit_height = max(height, rendered_heading_height)

            # Never let a translated block cross the printable bottom edge.
            # If a chain of expanded headings consumes space, the affected body
            # block is scaled vertically inside the remaining page area.
            bottom_guard = max(18.0, 0.025 * self.page_height)
            available_page_height = max(0.65 * size, y - bottom_guard)
            fit_height = min(fit_height, available_page_height)

            while line_count * size * line_height > fit_height and line_height >= 1:
                line_height -= 0.05

            required_height = line_count * size * line_height
            vertical_scale = min(1.0, fit_height / required_height) if required_height > 0 else 1.0
            if vertical_scale < 0.999:
                log.info(
                    "PDF_TEXT_SHRINK_VERTICAL block=%s lines=%s scale=%.3f height=%.1f required=%.1f",
                    id,
                    lidx + 1,
                    vertical_scale,
                    fit_height,
                    required_height,
                )

            if ops_vals:
                rendered_height = required_height * vertical_scale
                rendered_bottom = y - rendered_height + 0.2 * size * vertical_scale
                rendered_regions.append(
                    (
                        x0,
                        x1,
                        rendered_bottom,
                        size * vertical_scale,
                        pstk[id].y0,
                    )
                )

            line_gap_counts: dict[int, int] = {}
            line_justify_counts: dict[int, int] = {}
            for vals in ops_vals:
                if vals["type"] != OpType.MATRIX_TEXT:
                    line_gap_counts[vals["lidx"]] = max(
                        line_gap_counts.get(vals["lidx"], 0),
                        vals.get("word_index", 0),
                    )
                    line_justify_counts[vals["lidx"]] = max(
                        line_justify_counts.get(vals["lidx"], 0),
                        vals.get("justify_index", 0),
                    )

            for vals in ops_vals:
                if vals["type"] == OpType.MATRIX_TEXT:
                    ops_list.append(
                        gen_op_txt_matrix(
                            vals["font"],
                            vals["size"],
                            vals["matrix"],
                            vals["rtxt"],
                        )
                    )
                    continue

                center_shift = 0.0
                justify_shift = 0.0
                line_width = line_widths.get(vals["lidx"], x1 - x0)
                scaled_line_width = line_width * vertical_scale
                if centered:
                    center_shift = max(
                        0.0,
                        (x1 - x0 - scaled_line_width) / 2,
                    )
                elif not is_heading and vals["lidx"] < lidx:
                    if is_cjk_language:
                        gap_count = line_justify_counts.get(vals["lidx"], 0)
                        extra_width = max(0.0, x1 - x0 - scaled_line_width)
                        per_gap = extra_width / gap_count if gap_count > 0 else 0.0
                        if (
                            gap_count > 0
                            and scaled_line_width >= 0.7 * (x1 - x0)
                            and per_gap <= 0.20 * size
                        ):
                            justify_shift = vals.get("justify_index", 0) * per_gap
                    else:
                        gap_count = line_gap_counts.get(vals["lidx"], 0)
                        if gap_count > 0 and scaled_line_width >= 0.65 * (x1 - x0):
                            extra_width = max(0.0, x1 - x0 - scaled_line_width)
                            justify_shift = (
                                vals.get("word_index", 0) * extra_width / gap_count
                            )
                render_x = (
                    x0
                    + (vals["x"] - x0) * vertical_scale
                    + center_shift
                    + justify_shift
                )
                render_dy = vals["dy"] * vertical_scale
                render_line_step = vals["lidx"] * size * line_height * vertical_scale
                if vals["type"] == OpType.TEXT:
                    ops_list.append(
                        gen_op_txt(
                            vals["font"],
                            vals["size"] * vertical_scale,
                            render_x,
                            render_dy + y - render_line_step,
                            vals["rtxt"],
                        )
                    )
                elif vals["type"] == OpType.LINE:
                    ops_list.append(
                        gen_op_line(
                            render_x,
                            render_dy + y - render_line_step,
                            vals["xlen"] * vertical_scale,
                            vals["ylen"] * vertical_scale,
                            vals["linewidth"] * vertical_scale,
                        )
                    )

        for l in lstk:  
            if l.linewidth < 5:  
                ops_list.append(gen_op_line(l.pts[0][0], l.pts[0][1], l.pts[1][0] - l.pts[0][0], l.pts[1][1] - l.pts[0][1], l.linewidth))

        ops = f"BT {''.join(ops_list)}ET "
        return ops


class OpType(Enum):
    TEXT = "text"
    MATRIX_TEXT = "matrix_text"
    LINE = "line"
