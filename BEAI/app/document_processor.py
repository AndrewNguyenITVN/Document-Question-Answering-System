import io
import json
import logging
import subprocess
import sys
import re
import unicodedata
from pathlib import Path
from typing import Any, Callable

import fitz
from PIL import Image

from app.config import Settings
from app.schemas import ChunkMetadata, ChunkResponse, ProcessDocumentRequest

logger = logging.getLogger("dqas-ai")

class DocumentPage:
    def __init__(
        self,
        page_number: int,
        image: Image.Image | None,
        text: str = "",
        tables: list[dict[str, Any]] | None = None,
    ):
        self.page_number = page_number
        self.image = image
        self.text = text
        self.tables = tables or []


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
            section_state = self._normalize_section_state(request.sectionState)

            is_markdown = self._is_markdown(file_path, request.fileType or request.contentType)
            for page, page_text in zip(pages, raw_text_pages):
                check_cancelled()
                parent_blocks = (
                    self._chunk_markdown(page_text)
                    if is_markdown
                    else self._chunk_page(page_text, max_chars=2800)
                )
                for parent_order, (parent_content, layout_type) in enumerate(parent_blocks):
                    parent_content = sanitize_text(parent_content)
                    if not parent_content:
                        continue
                    section_heading = self._detect_section_heading(parent_content, layout_type)
                    if section_heading is not None:
                        section_state = self._next_section_state(
                            section_state["headingPath"],
                            section_heading[0],
                            section_heading[1],
                        )
                    parent_id = f"p{page.page_number}:b{parent_order}"
                    anchor = self._markdown_anchor(section_state["sectionTitle"]) if is_markdown else None
                    for child_order, content in enumerate(self._split_search_windows(parent_content)):
                        section_chunk_index = section_state["sectionChunkIndex"]
                        child_layout = f"{layout_type}_child"
                        extra = {
                            "fileType": request.fileType or request.contentType,
                            "contentType": "markdown" if is_markdown else "pdf_text",
                            "granularity": "child",
                            "parentId": parent_id,
                            "parentContent": parent_content,
                            "childIndex": child_order,
                            "pageNumbers": [page.page_number],
                        }
                        if anchor:
                            extra["anchor"] = anchor
                        metadata = ChunkMetadata(
                            userId=user_id,
                            documentId=request.documentId,
                            documentName=document_name,
                            pageNumber=page.page_number,
                            chunkIndex=chunk_index,
                            layoutType=child_layout,
                            excerpt=self._excerpt(content),
                            content=content,
                            filePath=str(file_path),
                            sectionNumber=section_state["sectionNumber"],
                            sectionTitle=section_state["sectionTitle"],
                            headingPath=section_state["headingPath"],
                            sectionKey=section_state["sectionKey"],
                            sectionChunkIndex=section_chunk_index,
                            extra=extra,
                        )
                        chunks.append(
                            ChunkResponse(
                                chunkIndex=chunk_index,
                                content=content,
                                textContent=parent_content,
                                pageNumber=page.page_number,
                                imageDescription=None,
                                layoutType=child_layout,
                                tokenCount=len(content.split()),
                                bbox=None,
                                metadataJson=metadata.model_copy(update={"content": None}).model_dump_json(ensure_ascii=False),
                            )
                        )
                        metadatas.append(metadata)
                        chunk_index += 1
                        if section_state["sectionKey"] is not None:
                            section_state["sectionChunkIndex"] = int(section_chunk_index or 0) + 1

                for table in page.tables:
                    table_content = sanitize_text(str(table.get("markdown") or ""))
                    if not table_content:
                        continue
                    structured_rows = table.get("structuredRows") or []
                    structured_records = table.get("structuredRecords") or []
                    embedding_text = sanitize_text(str(table.get("embeddingText") or table_content))
                    section_chunk_index = section_state["sectionChunkIndex"]
                    table_extra = {
                        "fileType": request.fileType or request.contentType,
                        "source": "pymupdf_find_tables",
                        "tableIndex": table.get("tableIndex"),
                        "tableRows": table.get("tableRows"),
                        "tableCols": table.get("tableCols"),
                        "tableBBox": table.get("tableBBox"),
                        "tableHeader": table.get("tableHeader"),
                        "tableMarkdown": table_content,
                        "structuredRows": structured_rows,
                        "structuredRecords": structured_records,
                        "provenance": {
                            "documentId": request.documentId,
                            "pageNumber": page.page_number,
                            "tableIndex": table.get("tableIndex"),
                            "bbox": table.get("tableBBox"),
                        },
                        "contentType": "pdf_table",
                        "granularity": "child",
                        "parentId": f"p{page.page_number}:table{table.get('tableIndex')}",
                        "parentContent": table_content,
                        "pageNumbers": [page.page_number],
                    }
                    metadata = ChunkMetadata(
                        userId=user_id,
                        documentId=request.documentId,
                        documentName=document_name,
                        pageNumber=page.page_number,
                        chunkIndex=chunk_index,
                        layoutType="table",
                        excerpt=self._excerpt(embedding_text),
                        content=embedding_text,
                        filePath=str(file_path),
                        sectionNumber=section_state["sectionNumber"],
                        sectionTitle=section_state["sectionTitle"],
                        headingPath=section_state["headingPath"],
                        sectionKey=section_state["sectionKey"],
                        sectionChunkIndex=section_chunk_index,
                        extra=table_extra,
                    )
                    chunks.append(
                        ChunkResponse(
                            chunkIndex=chunk_index,
                            content=embedding_text,
                            textContent=table_content,
                            pageNumber=page.page_number,
                            layoutType="table",
                            tokenCount=len(embedding_text.split()),
                            metadataJson=metadata.model_copy(update={"content": None}).model_dump_json(ensure_ascii=False),
                        )
                    )
                    metadatas.append(metadata)
                    chunk_index += 1
                    if section_state["sectionKey"] is not None:
                        section_state["sectionChunkIndex"] = int(section_chunk_index or 0) + 1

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
        if self._is_markdown(file_path, file_type):
            text = file_path.read_text(encoding="utf-8-sig", errors="replace")
            return [DocumentPage(1, None, text)]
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
                tables = self._extract_page_tables(page)
                image = None
                if len(text) < self.ocr_min_text_chars:
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                pages.append(DocumentPage(page_number, image, text, tables))
        finally:
            doc.close()
        return pages

    def _extract_page_tables(self, page: fitz.Page) -> list[dict[str, Any]]:
        if not hasattr(page, "find_tables"):
            return []
        try:
            table_finder = page.find_tables()
        except Exception as exc:
            logger.warning("TABLE_EXTRACTION_FAILED page=%s error=%s", page.number + 1, exc)
            return []

        extracted: list[dict[str, Any]] = []
        for table_index, table in enumerate(getattr(table_finder, "tables", []) or []):
            try:
                rows = self._normalize_table_rows(table.extract())
            except Exception as exc:
                logger.warning("TABLE_EXTRACT_FAILED page=%s table=%s error=%s", page.number + 1, table_index, exc)
                continue
            markdown = self._table_to_markdown(rows)
            if not markdown:
                continue
            table_cols = max((len(row) for row in rows), default=0)
            table_bbox = [round(float(value), 2) for value in (getattr(table, "bbox", None) or [])]
            records = self._table_to_records(rows)
            extracted.append(
                {
                    "tableIndex": table_index,
                    "tableRows": len(rows),
                    "tableCols": table_cols,
                    "tableBBox": table_bbox,
                    "tableHeader": rows[0] if rows else [],
                    "markdown": markdown,
                    "structuredRows": rows,
                    "structuredRecords": records,
                    "embeddingText": self._table_to_embedding_text(rows),
                }
            )
        return extracted

    @staticmethod
    def _normalize_table_rows(rows: list[list[Any]] | None) -> list[list[str]]:
        normalized: list[list[str]] = []
        for row in rows or []:
            cells = [sanitize_text("" if cell is None else str(cell)).replace("\n", " ") for cell in row]
            if any(cells):
                normalized.append(cells)
        return normalized

    @staticmethod
    def _table_to_markdown(rows: list[list[str]]) -> str:
        if not rows:
            return ""
        width = max(len(row) for row in rows)
        normalized = [row + [""] * (width - len(row)) for row in rows]
        header = [cell or f"Column {index + 1}" for index, cell in enumerate(normalized[0])]
        body = normalized[1:] or [[""] * width]

        def escape_cell(value: str) -> str:
            return value.replace("|", "\\|").strip()

        lines = [
            "| " + " | ".join(escape_cell(cell) for cell in header) + " |",
            "| " + " | ".join("---" for _ in header) + " |",
        ]
        lines.extend("| " + " | ".join(escape_cell(cell) for cell in row) + " |" for row in body)
        return "\n".join(lines)

    @staticmethod
    def _table_to_records(rows: list[list[str]]) -> list[dict[str, str]]:
        if not rows:
            return []
        width = max(len(row) for row in rows)
        raw_headers = (rows[0] + [""] * width)[:width]
        seen: dict[str, int] = {}
        headers: list[str] = []
        for index, value in enumerate(raw_headers):
            base = value.strip() or f"Column {index + 1}"
            seen[base] = seen.get(base, 0) + 1
            headers.append(base if seen[base] == 1 else f"{base} ({seen[base]})")
        return [
            {
                header: (row[index] if index < len(row) else "")
                for index, header in enumerate(headers)
            }
            for row in rows[1:]
        ]

    @classmethod
    def _table_to_embedding_text(cls, rows: list[list[str]]) -> str:
        if not rows:
            return ""
        records = cls._table_to_records(rows)
        headers = list(records[0]) if records else [
            cell.strip() or f"Column {index + 1}" for index, cell in enumerate(rows[0])
        ]
        lines = ["Table columns: " + "; ".join(headers) + "."]
        for row_index, record in enumerate(records, start=1):
            values = [f"{header} = {value}" for header, value in record.items() if value]
            if values:
                lines.append(f"Row {row_index}: " + "; ".join(values) + ".")
        return "\n".join(lines)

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
    def _is_markdown(file_path: Path, file_type: str | None) -> bool:
        normalized = str(file_type or "").casefold()
        return file_path.suffix.casefold() in {".md", ".markdown"} or "markdown" in normalized

    def release_gpu(self) -> None:
        """Release the lazy PaddleOCR subprocess after another task claims the GPU."""
        self.ocr.close()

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
        normalized_blocks = [block for block in self._group_logical_blocks(text or "") if sanitize_text(block)]
        if not normalized_blocks:
            return []

        chunks: list[tuple[str, str]] = []
        current: list[str] = []
        current_type = self._detect_layout(normalized_blocks[0])

        for block in normalized_blocks:
            block = sanitize_text(block)
            layout_type = self._detect_layout(block)
            candidate = "\n".join(current + [block]).strip()
            should_split = (
                layout_type == "title"
                or current_type == "title"
                or (len(candidate) > max_chars and not self._is_question_block(candidate))
            )
            if current and should_split:
                chunks.append(("\n".join(current).strip(), current_type))
                current = [block]
                current_type = layout_type
            else:
                current.append(block)
                current_type = current_type if current_type != "paragraph" else layout_type

        if current:
            chunks.append(("\n".join(current).strip(), current_type))
        return self._merge_title_chunks(chunks)

    def _chunk_markdown(self, text: str) -> list[tuple[str, str]]:
        """Preserve Markdown's semantic blocks instead of flattening it as an image/PDF page."""
        blocks: list[tuple[str, str]] = []
        lines = (text or "").splitlines()
        index = 0
        paragraph: list[str] = []

        def flush_paragraph() -> None:
            if paragraph:
                value = "\n".join(paragraph).strip()
                if value:
                    blocks.append((value, "markdown_paragraph"))
                paragraph.clear()

        while index < len(lines):
            raw = lines[index]
            stripped = raw.strip()
            fence = re.match(r"^(`{3,}|~{3,})", stripped)
            if fence:
                flush_paragraph()
                marker = fence.group(1)[0]
                code = [raw]
                index += 1
                while index < len(lines):
                    code.append(lines[index])
                    if re.match(rf"^\s*{re.escape(marker)}{{3,}}\s*$", lines[index]):
                        index += 1
                        break
                    index += 1
                blocks.append(("\n".join(code).strip(), "markdown_code"))
                continue
            if re.match(r"^#{1,6}\s+\S", stripped):
                flush_paragraph()
                blocks.append((stripped, "markdown_heading"))
                index += 1
                continue
            if stripped and "|" in stripped and index + 1 < len(lines) and re.match(
                r"^\s*\|?\s*:?-{3,}", lines[index + 1]
            ):
                flush_paragraph()
                table = [raw, lines[index + 1]]
                index += 2
                while index < len(lines) and "|" in lines[index] and lines[index].strip():
                    table.append(lines[index])
                    index += 1
                blocks.append(("\n".join(table).strip(), "markdown_table"))
                continue
            if re.match(r"^\s*(?:[-*+] |\d+[.)] )\S", raw):
                flush_paragraph()
                items = [raw]
                index += 1
                while index < len(lines):
                    candidate = lines[index]
                    if not candidate.strip():
                        break
                    if re.match(r"^\s*(?:[-*+] |\d+[.)] )\S", candidate) or candidate.startswith(("  ", "\t")):
                        items.append(candidate)
                        index += 1
                        continue
                    break
                blocks.append(("\n".join(items).strip(), "markdown_list"))
                continue
            if not stripped:
                flush_paragraph()
            else:
                paragraph.append(raw)
            index += 1
        flush_paragraph()
        return blocks

    @staticmethod
    def _split_search_windows(text: str, max_chars: int = 1050, overlap_chars: int = 160) -> list[str]:
        value = sanitize_text(text)
        if len(value) <= max_chars:
            return [value] if value else []
        windows: list[str] = []
        start = 0
        while start < len(value):
            end = min(len(value), start + max_chars)
            if end < len(value):
                minimum = start + int(max_chars * 0.62)
                boundaries = [
                    value.rfind("\n\n", minimum, end),
                    value.rfind(". ", minimum, end),
                    value.rfind("\n", minimum, end),
                    value.rfind(" ", minimum, end),
                ]
                boundary = max(boundaries)
                if boundary > minimum:
                    end = boundary + (1 if value[boundary] == "\n" else 2)
            window = value[start:end].strip()
            if window:
                windows.append(window)
            if end >= len(value):
                break
            next_start = max(start + 1, end - overlap_chars)
            while next_start < end and next_start > 0 and not value[next_start - 1].isspace():
                next_start += 1
            start = min(next_start, end)
        return windows

    @staticmethod
    def _markdown_anchor(title: str | None) -> str | None:
        if not title:
            return None
        value = unicodedata.normalize("NFKD", title.casefold())
        value = "".join(char for char in value if not unicodedata.combining(char))
        value = re.sub(r"[^a-z0-9\s-]", "", value)
        return re.sub(r"[\s-]+", "-", value).strip("-") or None

    @staticmethod
    def _merge_title_chunks(chunks: list[tuple[str, str]]) -> list[tuple[str, str]]:
        merged: list[tuple[str, str]] = []
        pending_titles: list[str] = []
        for content, layout_type in chunks:
            if layout_type == "title":
                pending_titles.append(content)
                continue
            if pending_titles:
                content = "\n".join(pending_titles + [content]).strip()
                pending_titles = []
            merged.append((content, layout_type))
        if pending_titles:
            if merged:
                previous_content, previous_type = merged[-1]
                merged[-1] = ("\n".join([previous_content] + pending_titles).strip(), previous_type)
            else:
                merged.append(("\n".join(pending_titles).strip(), "title"))
        return merged

    @staticmethod
    def _group_logical_blocks(text: str) -> list[str]:
        blocks: list[str] = []
        current: list[str] = []

        def flush_current() -> None:
            if current:
                blocks.append("\n".join(current).strip())
                current.clear()

        for raw_line in (text or "").splitlines():
            line = raw_line.strip()
            if not line:
                flush_current()
                continue
            if DocumentProcessor._detect_section_heading(line, "title") is not None:
                flush_current()
                blocks.append(line)
                continue
            if DocumentProcessor._starts_new_question_block(line, current):
                flush_current()
            current.append(line)

        flush_current()
        return blocks

    @staticmethod
    def _continues_previous_block(text: str) -> bool:
        clean = text.strip()
        if not clean:
            return False
        if re.match(r"^[a-zA-Z]\)\s+", clean):
            return True
        if re.match(r"^[A-Da-d][\).]\s+", clean):
            return True
        if re.match(r"^\d+[\).]\s+", clean) and len(clean) < 160:
            return True
        return False

    @staticmethod
    def _starts_new_question_block(line: str, current: list[str]) -> bool:
        if not current:
            return False
        if DocumentProcessor._continues_previous_block(line):
            return False
        previous_has_option = any(DocumentProcessor._continues_previous_block(item) for item in current)
        if previous_has_option and re.search(r"\?$", line):
            return True
        if re.match(r"^\d+\.\s+\S", line) and len(line) < 220:
            return True
        return False

    @staticmethod
    def _is_question_block(text: str) -> bool:
        clean = text.strip()
        if not clean:
            return False
        has_question_number = re.search(r"(?m)^\d+\.\s+\S", clean) is not None
        option_count = len(re.findall(r"(?m)^[a-zA-Z][\).]\s+\S", clean))
        return has_question_number and option_count > 0

    @staticmethod
    def _empty_section_state() -> dict[str, Any]:
        return {
            "sectionNumber": None,
            "sectionTitle": None,
            "headingPath": [],
            "sectionKey": None,
            "sectionChunkIndex": None,
        }

    @classmethod
    def _normalize_section_state(cls, value: dict[str, Any] | None) -> dict[str, Any]:
        if not isinstance(value, dict):
            return cls._empty_section_state()
        heading_path = [
            sanitize_text(str(item))
            for item in value.get("headingPath") or []
            if sanitize_text(str(item))
        ]
        try:
            section_chunk_index = int(value["sectionChunkIndex"]) if value.get("sectionChunkIndex") is not None else None
        except (TypeError, ValueError):
            section_chunk_index = None
        return {
            "sectionNumber": sanitize_text(str(value.get("sectionNumber") or "")) or None,
            "sectionTitle": sanitize_text(str(value.get("sectionTitle") or "")) or None,
            "headingPath": heading_path,
            "sectionKey": sanitize_text(str(value.get("sectionKey") or "")) or None,
            "sectionChunkIndex": section_chunk_index,
        }

    def _next_section_state(
        self,
        current_path: list[str],
        section_number: str,
        section_title: str,
    ) -> dict[str, Any]:
        heading = section_title if section_number.startswith("md:") else f"{section_number} {section_title}".strip()
        depth = self._section_depth(section_number)
        heading_path = current_path[: max(depth - 1, 0)] + [heading]
        return {
            "sectionNumber": None if section_number.startswith("md:") else section_number,
            "sectionTitle": section_title,
            "headingPath": heading_path,
            "sectionKey": self._section_key(section_number, section_title),
            "sectionChunkIndex": 0,
        }

    @staticmethod
    def _detect_section_heading(text: str, layout_type: str) -> tuple[str, str] | None:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return None
        first_line = re.sub(r"\s+", " ", lines[0]).strip(" :-\t")
        markdown = re.match(r"^(?P<marks>#{1,6})\s+(?P<title>.+)$", lines[0])
        if markdown is not None:
            return f"md:{len(markdown.group('marks'))}", markdown.group("title").strip()
        match = re.match(
            r"^(?P<number>(?:\d+\.)+\d+|chapter\s+\d+)\s+(?P<title>[^\n]{3,160})$",
            first_line,
            re.IGNORECASE,
        )
        if match is None:
            return None
        title = match.group("title").strip(" .:-\t")
        if not title:
            return None
        if layout_type != "title" and len(first_line) > 180:
            return None
        number = re.sub(r"\s+", " ", match.group("number")).strip()
        return number, title

    @staticmethod
    def _section_depth(section_number: str) -> int:
        normalized = section_number.strip().lower()
        if normalized.startswith("md:"):
            try:
                return max(1, min(6, int(normalized.split(":", 1)[1])))
            except ValueError:
                return 1
        if normalized.startswith("chapter "):
            return 1
        return section_number.count(".") + 1

    @staticmethod
    def _section_key(section_number: str, section_title: str) -> str:
        value = f"{section_number} {section_title}".lower()
        value = unicodedata.normalize("NFKD", value)
        value = "".join(char for char in value if not unicodedata.combining(char))
        value = re.sub(r"[^a-z0-9.]+", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _detect_layout(text: str) -> str:
        clean = text.strip()
        if not clean:
            return "paragraph"
        if re.match(r"^#{1,6}\s+\S", clean):
            return "markdown_heading"
        if DocumentProcessor._detect_section_heading(clean, "title") is not None:
            return "title"
        if DocumentProcessor._continues_previous_block(clean):
            return "paragraph"
        if len(clean) < 120 and clean.isupper() and len(clean.split()) >= 2:
            return "title"
        if "|" in clean or re.search(r"(?m)(?:^|\s)[┌┬┐├┼┤└┴┘│─]+(?:\s|$)", clean):
            return "table"
        if re.search(r"_{3,}|☐|□|\[\s?\]|:\s*$", clean):
            return "form_field"
        if re.match(r"^\s*(hình|figure|image|ảnh)\s+\d+", clean, re.IGNORECASE):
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
        "\ufffd" if 0xD800 <= ord(char) <= 0xDFFF else char
        for char in text
        if char == "\n" or char == "\r" or char == "\t" or ord(char) >= 32
    ).strip()
