import io
import json
import logging
import re
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

from app.schemas import ChunkMetadata, ChunkResponse, ProcessDocumentRequest

logger = logging.getLogger("dqas-ai")


class DocumentPage:
    def __init__(self, page_number: int, image: Image.Image | None, text: str = ""):
        self.page_number = page_number
        self.image = image
        self.text = text


class OcrEngine:
    def __init__(self, lang: str):
        self.lang = lang
        self._ocr = None

    def _load(self):
        if self._ocr is None:
            from paddleocr import PaddleOCR

            # PaddleOCR 3.x removed show_log/use_angle_cls. Keep kwargs compatible with the installed version.
            self._ocr = PaddleOCR(lang=self.lang, use_textline_orientation=True)
        return self._ocr

    def image_to_text(self, image: Image.Image) -> str:
        ocr = self._load()
        try:
            result = ocr.ocr(self._to_rgb_array(image))
        except TypeError:
            result = ocr.ocr(self._to_rgb_array(image), cls=True)
        lines = self._extract_text_lines(result)
        return "\n".join(lines).strip()

    def _extract_text_lines(self, result) -> list[str]:
        lines: list[str] = []
        if result is None:
            return lines
        if isinstance(result, dict):
            for key in ("rec_texts", "texts"):
                value = result.get(key)
                if isinstance(value, list):
                    lines.extend(str(v) for v in value if str(v).strip())
            for key in ("text", "transcription"):
                value = result.get(key)
                if isinstance(value, str) and value.strip():
                    lines.append(value)
            for value in result.values():
                if isinstance(value, (list, tuple, dict)):
                    lines.extend(self._extract_text_lines(value))
            return lines
        if isinstance(result, (list, tuple)):
            for item in result:
                if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], (list, tuple)) and item[1]:
                    lines.append(str(item[1][0]))
                else:
                    lines.extend(self._extract_text_lines(item))
        return lines

    @staticmethod
    def _to_rgb_array(image: Image.Image):
        import numpy as np

        return np.array(image.convert("RGB"))


class DocumentProcessor:
    def __init__(self, ocr_lang: str):
        self.ocr = OcrEngine(ocr_lang)

    def process(self, request: ProcessDocumentRequest) -> tuple[list[str], list[ChunkResponse], list[ChunkMetadata]]:
        file_path = Path(request.filePath)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        pages = self._load_pages(file_path, request.fileType or request.contentType)
        raw_text_pages: list[str] = []
        for page in pages:
            text = page.text.strip()
            if page.image is not None:
                try:
                    ocr_text = self.ocr.image_to_text(page.image)
                except Exception as exc:
                    logger.exception("OCR_FAILED page=%s file=%s error=%s", page.page_number, file_path, exc)
                    ocr_text = ""
                text = self._merge_text(text, ocr_text)
            raw_text_pages.append(text)

        chunks: list[ChunkResponse] = []
        metadatas: list[ChunkMetadata] = []
        chunk_index = 0
        document_name = request.filename or file_path.name
        user_id = str(request.userId or "default")

        for page_number, page_text in enumerate(raw_text_pages, start=1):
            for content, layout_type in self._chunk_page(page_text):
                metadata = ChunkMetadata(
                    userId=user_id,
                    documentId=request.documentId,
                    documentName=document_name,
                    pageNumber=page_number,
                    chunkIndex=chunk_index,
                    layoutType=layout_type,
                    excerpt=self._excerpt(content),
                    content=content,
                    filePath=str(file_path),
                    extra={"fileType": request.fileType or request.contentType},
                )
                chunks.append(
                    ChunkResponse(
                        chunkIndex=chunk_index,
                        content=content,
                        textContent=content,
                        pageNumber=page_number,
                        imageDescription=None,
                        layoutType=layout_type,
                        tokenCount=len(content.split()),
                        bbox=None,
                        metadataJson=metadata.model_copy(update={"content": None}).model_dump_json(ensure_ascii=False),
                    )
                )
                metadatas.append(metadata)
                chunk_index += 1

        if not chunks:
            raise ValueError("No text chunks extracted from document. OCR may have failed or the file is empty.")

        return raw_text_pages, chunks, metadatas

    def _load_pages(self, file_path: Path, file_type: str | None) -> list[DocumentPage]:
        suffix = file_path.suffix.lower()
        normalized = (file_type or "").lower()
        if suffix == ".pdf" or "pdf" in normalized:
            return self._load_pdf(file_path)
        return [DocumentPage(1, Image.open(file_path).convert("RGB"))]

    @staticmethod
    def _load_pdf(file_path: Path) -> list[DocumentPage]:
        pages: list[DocumentPage] = []
        doc = fitz.open(file_path)
        try:
            for i, page in enumerate(doc, start=1):
                text = page.get_text("text").strip()
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                pages.append(DocumentPage(i, image, text))
        finally:
            doc.close()
        return pages

    @staticmethod
    def _merge_text(pdf_text: str, ocr_text: str) -> str:
        if not pdf_text:
            return ocr_text
        if not ocr_text:
            return pdf_text
        if len(ocr_text) > len(pdf_text) * 1.25:
            return ocr_text
        return pdf_text

    def _chunk_page(self, text: str, max_chars: int = 1400) -> list[tuple[str, str]]:
        blocks = [b.strip() for b in re.split(r"\n\s*\n|(?<=\.)\s+(?=[A-ZÀ-Ỹ])", text or "") if b.strip()]
        if not blocks:
            return []

        chunks: list[tuple[str, str]] = []
        current: list[str] = []
        current_type = self._detect_layout(blocks[0])

        for block in blocks:
            layout_type = self._detect_layout(block)
            candidate = "\n".join(current + [block]).strip()
            if current and (len(candidate) > max_chars or layout_type == "title"):
                chunks.append(("\n".join(current).strip(), current_type))
                current = [block]
                current_type = layout_type
            else:
                current.append(block)
                current_type = current_type if current_type != "paragraph" else layout_type

        if current:
            chunks.append(("\n".join(current).strip(), current_type))
        return chunks

    @staticmethod
    def _detect_layout(text: str) -> str:
        clean = text.strip()
        if not clean:
            return "paragraph"
        if len(clean) < 120 and (clean.isupper() or not clean.endswith(".")):
            return "title"
        if "|" in clean or re.search(r"\s{2,}", clean) and len(clean.splitlines()) > 2:
            return "table"
        if re.search(r"_{3,}|☐|□|\[\s?\]|:\s*$", clean):
            return "form_field"
        if re.search(r"\b(hình|figure|image|ảnh)\b", clean, re.IGNORECASE):
            return "image"
        return "paragraph"

    @staticmethod
    def _excerpt(text: str, limit: int = 500) -> str:
        compact = re.sub(r"\s+", " ", text).strip()
        return compact[:limit]


def metadata_to_json(metadata: dict[str, Any]) -> str:
    return json.dumps(metadata, ensure_ascii=False)
