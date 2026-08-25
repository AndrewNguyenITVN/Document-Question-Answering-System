from __future__ import annotations

import html
import re
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

from .dataset import Sample, category_tags
from .io_utils import write_jsonl


STOPWORDS = {"the", "a", "an", "of", "to", "in", "and", "or", "for", "is", "are", "was", "were", "what", "how", "which", "who", "on", "as", "by", "from"}


def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9.%$]+", " ", value.lower()).strip()


def content_tokens(value: str) -> set[str]:
    return {token for token in normalize(value).split() if token not in STOPWORDS and len(token) > 1}


def candidate_indices(raw_page: int, page_count: int) -> list[int]:
    return [index for index in dict.fromkeys((raw_page - 1, raw_page, raw_page + 1)) if 0 <= index < page_count]


def text_score(sample: Sample, text: str) -> dict:
    page_tokens = content_tokens(text)
    answer_tokens = content_tokens(sample.answer)
    question_tokens = content_tokens(sample.question)
    answer_found = sorted(answer_tokens & page_tokens)
    question_found = sorted(question_tokens & page_tokens)
    return {
        "answer_token_coverage": len(answer_found) / len(answer_tokens) if answer_tokens else 0.0,
        "question_token_coverage": len(question_found) / len(question_tokens) if question_tokens else 0.0,
        "answer_tokens_found": answer_found,
    }


def snippet(text: str, sample: Sample, limit: int = 700) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= limit:
        return compact
    terms = list(content_tokens(sample.answer)) + list(content_tokens(sample.question))
    lowered = compact.lower()
    positions = [lowered.find(term) for term in terms if lowered.find(term) >= 0]
    start = max(min(positions, default=0) - limit // 3, 0)
    return compact[start:start + limit]


def render_page(page: fitz.Page, path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pixmap = page.get_pixmap(matrix=fitz.Matrix(1.25, 1.25), alpha=False)
    pixmap.save(path)


def build_audit_log(samples: list[Sample], pdf_root: Path, views_root: Path, output: Path) -> list[dict]:
    by_doc: dict[str, list[Sample]] = {}
    for sample in samples:
        by_doc.setdefault(sample.doc_id, []).append(sample)
    row_by_id = {}
    for doc_id, doc_samples in by_doc.items():
        pdf_path = pdf_root / doc_id
        with fitz.open(pdf_path) as document:
            page_count = document.page_count
            for sample in doc_samples:
                candidates = []
                all_indices = sorted({index for raw in sample.raw_evidence_pages for index in candidate_indices(raw, page_count)})
                for index in all_indices:
                    page = document.load_page(index)
                    text = page.get_text("text")
                    image_path = views_root / doc_id / f"page_{index:04d}.png"
                    render_page(page, image_path)
                    candidates.append({
                        "page_idx": index,
                        "relative_to_raw": [index - raw for raw in sample.raw_evidence_pages],
                        "image_path": str(image_path.resolve()),
                        "text_score": text_score(sample, text),
                        "text_snippet": snippet(text, sample),
                    })
                row_by_id[sample.sample_id] = {
                    "sample_id": sample.sample_id,
                    "doc_id": sample.doc_id,
                    "question": sample.question,
                    "answer": sample.answer,
                    "answer_format": sample.answer_format,
                    "evidence_sources": sample.evidence_sources,
                    "category_tags": sorted(category_tags(sample)),
                    "raw_evidence_pages": sample.raw_evidence_pages,
                    "pdf_page_count": page_count,
                    "candidates": candidates,
                    "audit_status": "pending_manual_review",
                }
    rows = [row_by_id[sample.sample_id] for sample in samples]
    write_jsonl(output, rows)
    return rows


def write_html(rows: list[dict], output: Path) -> None:
    cards = []
    for row in rows:
        candidates = []
        for candidate in row["candidates"]:
            path = Path(candidate["image_path"])
            relative = Path("views") / row["doc_id"] / path.name
            score = candidate["text_score"]
            candidates.append(
                f"<section><h4>PDF index {candidate['page_idx']} | answer coverage {score['answer_token_coverage']:.2f}</h4>"
                f"<img src='{html.escape(relative.as_posix())}'><pre>{html.escape(candidate['text_snippet'])}</pre></section>"
            )
        cards.append(
            f"<article id='{row['sample_id']}'><h2>{row['sample_id']} - {html.escape(row['doc_id'])}</h2>"
            f"<p><b>Question:</b> {html.escape(row['question'])}</p><p><b>Gold:</b> {html.escape(row['answer'])}</p>"
            f"<p><b>Sources:</b> {html.escape(str(row['evidence_sources']))} | <b>raw:</b> {row['raw_evidence_pages']} | "
            f"<b>PDF pages:</b> {row['pdf_page_count']}</p>{''.join(candidates)}</article>"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "<!doctype html><meta charset='utf-8'><style>body{font-family:Arial;max-width:1400px;margin:auto}article{border-top:4px solid #333;margin:30px 0}section{display:inline-block;vertical-align:top;width:32%;margin:.5%}img{max-width:100%;max-height:560px}pre{white-space:pre-wrap;background:#eee;padding:8px}</style>"
        + "".join(cards), encoding="utf-8"
    )


def _font(size: int):
    candidates = (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/segoeui.ttf"))
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def _wrapped(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def write_contact_sheets(rows: list[dict], output_root: Path) -> list[Path]:
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    output_root.mkdir(parents=True, exist_ok=True)
    outputs = []
    title_font, body_font, small_font = _font(24), _font(18), _font(15)
    cell_w, image_h, gap = 360, 420, 18
    for doc_number, (doc_id, doc_rows) in enumerate(by_doc.items(), start=1):
        sample_blocks = []
        for row in doc_rows:
            candidates = row["candidates"]
            columns = min(3, max(1, len(candidates)))
            rows_count = (len(candidates) + columns - 1) // columns
            text_probe = Image.new("RGB", (cell_w * columns, 100), "white")
            probe = ImageDraw.Draw(text_probe)
            header_lines = _wrapped(probe, f"{row['sample_id']} | raw={row['raw_evidence_pages']} | Q: {row['question']} | GOLD: {row['answer']}", body_font, cell_w * columns - 20)
            header_h = 16 + len(header_lines) * 24
            block_h = header_h + rows_count * (image_h + 42) + gap
            sample_blocks.append((row, candidates, columns, header_lines, header_h, block_h))
        width = cell_w * 3 + 40
        height = 60 + sum(block[-1] for block in sample_blocks)
        sheet = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(sheet)
        draw.text((20, 16), f"Document {doc_number}: {doc_id}", fill="black", font=title_font)
        y = 58
        for row, candidates, columns, header_lines, header_h, block_h in sample_blocks:
            draw.rectangle((10, y, width - 10, y + block_h - gap), outline="#444", width=2)
            ty = y + 8
            for line in header_lines:
                draw.text((20, ty), line, fill="black", font=body_font)
                ty += 24
            grid_y = y + header_h
            for index, candidate in enumerate(candidates):
                col, grid_row = index % columns, index // columns
                x = 20 + col * cell_w
                iy = grid_y + grid_row * (image_h + 42)
                with Image.open(candidate["image_path"]) as source:
                    thumb = source.convert("RGB")
                    thumb.thumbnail((cell_w - 24, image_h))
                    sheet.paste(thumb, (x + (cell_w - 24 - thumb.width) // 2, iy))
                relative = candidate["relative_to_raw"]
                draw.text((x, iy + image_h + 4), f"PDF idx={candidate['page_idx']} deltas={relative}", fill="#8b0000", font=small_font)
            y += block_h
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", doc_id)[:90]
        path = output_root / f"{doc_number:02d}_{safe}.jpg"
        sheet.save(path, quality=88, optimize=True)
        outputs.append(path)
    return outputs
