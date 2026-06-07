import io
import json
import logging
import subprocess
import sys
import re
from pathlib import Path
from typing import Any, Callable

import fitz
from PIL import Image

from app.config import Settings
from app.schemas import ChunkMetadata, ChunkResponse, ProcessDocumentRequest

logger = logging.getLogger("dqas-ai")


class DocumentPage:
    def __init__(self, page_number: int, image: Image.Image | None, text: str = ""):
        self.page_number = page_number
        self.image = image
        self.text = text


class OcrEngine:
    def __init__(self, lang: str, device: str):
        self.lang = lang
        self.device = device
        self._ocr = None
        self._worker: OcrWorker | None = None

    def _load(self):
        if self._ocr is None:
            from paddleocr import PaddleOCR

            # PaddleOCR 3.x removed show_log/use_angle_cls. Keep kwargs compatible with the installed version.
            logger.info("Loading OCR engine lang=%s device=%s", self.lang, self.device)
            self._ocr = PaddleOCR(lang=self.lang, use_textline_orientation=True, device=self.device)
        return self._ocr

    def image_to_text(self, image: Image.Image) -> str:
        if self.device.startswith("gpu"):
            return self._load_worker().image_to_text(image)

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

    def _load_worker(self) -> "OcrWorker":
        if self._worker is None or not self._worker.is_running():
            logger.info("Starting OCR worker lang=%s device=%s", self.lang, self.device)
            self._worker = OcrWorker(self.lang, self.device)
        return self._worker

    def close(self) -> None:
        if self._worker is not None:
            self._worker.close()
            self._worker = None


class OcrWorker:
    def __init__(self, lang: str, device: str):
        project_dir = Path(__file__).resolve().parents[1]
        venv_python = project_dir / ".venv" / "Scripts" / "python.exe"
        python_executable = str(venv_python) if venv_python.exists() else sys.executable
        self.process = subprocess.Popen(
            [python_executable, "-m", "app.ocr_worker", "--lang", lang, "--device", device],
            cwd=project_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        )
        message = self._read_message()
        if message.get("error"):
            self.close()
            raise RuntimeError(str(message["error"]))
        if not message.get("ready"):
            self.close()
            raise RuntimeError(f"OCR worker did not become ready: {message}")

    def image_to_text(self, image: Image.Image) -> str:
        if self.process.stdin is None:
            raise RuntimeError("OCR worker stdin is closed")

        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="PNG")
        import base64

        payload = {"image": base64.b64encode(buffer.getvalue()).decode("ascii")}
        self.process.stdin.write(json.dumps(payload) + "\n")
        self.process.stdin.flush()
        message = self._read_message()
        if message.get("error"):
            raise RuntimeError(str(message["error"]))
        return str(message.get("text") or "")

    def _read_message(self) -> dict[str, Any]:
        if self.process.stdout is None:
            raise RuntimeError("OCR worker stdout is closed")

        while True:
            line = self.process.stdout.readline()
            if not line:
                raise RuntimeError(f"OCR worker exited with code {self.process.poll()}")
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                return value

    def close(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()

    def is_running(self) -> bool:
        return self.process.poll() is None


class DocumentProcessingCancelled(Exception):
    pass


class DocumentProcessor:
    def __init__(self, settings: Settings):
        self.ocr_min_text_chars = settings.ocr_min_text_chars
        self.ocr = OcrEngine(settings.ocr_lang, self._resolve_ocr_device(settings.ocr_device))

    def process(
        self,
        request: ProcessDocumentRequest,
        should_cancel: Callable[[], bool] | None = None,
    ) -> tuple[list[str], list[ChunkResponse], list[ChunkMetadata]]:
        def check_cancelled() -> None:
            if should_cancel and should_cancel():
                raise DocumentProcessingCancelled(f"Document processing cancelled: {request.documentId}")

        try:
            file_path = Path(request.filePath)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            check_cancelled()
            pages = self._load_pages(file_path, request.fileType or request.contentType, request.pageStart, request.pageEnd)
            raw_text_pages: list[str] = []
            for page in pages:
                check_cancelled()
                text = page.text.strip()
                if page.image is not None and len(text) < self.ocr_min_text_chars:
                    try:
                        ocr_text = self.ocr.image_to_text(page.image)
                    except Exception as exc:
                        logger.exception("OCR_FAILED page=%s file=%s error=%s", page.page_number, file_path, exc)
                        ocr_text = ""
                    text = self._merge_text(text, ocr_text)
                raw_text_pages.append(text)
                check_cancelled()

            chunks: list[ChunkResponse] = []
            metadatas: list[ChunkMetadata] = []
            chunk_index = request.chunkIndexOffset or 0
            document_name = request.filename or file_path.name
            user_id = str(request.userId or "default")

            for page, page_text in zip(pages, raw_text_pages):
                check_cancelled()
                for content, layout_type in self._chunk_page(page_text):
                    content = sanitize_text(content)
                    if not content:
                        continue
                    metadata = ChunkMetadata(
                        userId=user_id,
                        documentId=request.documentId,
                        documentName=document_name,
                        pageNumber=page.page_number,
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
                            pageNumber=page.page_number,
                            imageDescription=None,
                            layoutType=layout_type,
                            tokenCount=len(content.split()),
                            bbox=None,
                            metadataJson=metadata.model_copy(update={"content": None}).model_dump_json(ensure_ascii=False),
                        )
                    )
                    metadatas.append(metadata)
                    chunk_index += 1

            if not chunks and request.pageStart is None and request.pageEnd is None:
                raise ValueError("No text chunks extracted from document. OCR may have failed or the file is empty.")

            return raw_text_pages, chunks, metadatas
        finally:
            self.ocr.close()

    def _load_pages(
        self,
        file_path: Path,
        file_type: str | None,
        page_start: int | None = None,
        page_end: int | None = None,
    ) -> list[DocumentPage]:
        suffix = file_path.suffix.lower()
        normalized = (file_type or "").lower()
        if suffix == ".pdf" or "pdf" in normalized:
            return self._load_pdf(file_path, page_start, page_end)
        return [DocumentPage(1, Image.open(file_path).convert("RGB"))]

    def _load_pdf(self, file_path: Path, page_start: int | None = None, page_end: int | None = None) -> list[DocumentPage]:
        pages: list[DocumentPage] = []
        doc = fitz.open(file_path)
        try:
            total_pages = len(doc)
            start = max(1, page_start or 1)
            end = min(total_pages, page_end or total_pages)
            for page_number in range(start, end + 1):
                page = doc.load_page(page_number - 1)
                text = page.get_text("text").strip()
                image = None
                if len(text) < self.ocr_min_text_chars:
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                pages.append(DocumentPage(page_number, image, text))
        finally:
            doc.close()
        return pages

    def count_pages(self, file_path: Path, file_type: str | None) -> int:
        suffix = file_path.suffix.lower()
        normalized = (file_type or "").lower()
        if suffix == ".pdf" or "pdf" in normalized:
            doc = fitz.open(file_path)
            try:
                return len(doc)
            finally:
                doc.close()
        return 1

    @staticmethod
    def _resolve_ocr_device(requested_device: str) -> str:
        normalized = (requested_device or "auto").strip().lower()
        if normalized == "auto":
            try:
                import torch

                if torch.cuda.is_available():
                    return "gpu:0"
            except Exception as exc:
                logger.warning("Unable to inspect CUDA support; falling back to cpu: %s", exc)
            return "cpu"
        return normalized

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


def sanitize_text(text: str | None) -> str:
    if not text:
        return ""
    return "".join(
        char
        for char in text
        if char == "\n" or char == "\r" or char == "\t" or ord(char) >= 32
    ).strip()
