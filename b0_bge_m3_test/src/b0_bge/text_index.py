from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import fitz

from .io_utils import read_jsonl, safe_doc_id, sha256_file, sha256_text, write_json, write_jsonl


EXTRACTOR_NAME = "PyMuPDF Page.get_text('text', sort=True)"


def extract_pages(pdf_path: Path, doc_id: str, cache_root: Path, force: bool = False) -> tuple[list[dict], dict]:
    target = cache_root / "bge_text" / safe_doc_id(doc_id)
    pages_path = target / "pages.jsonl"
    metadata_path = target / "metadata.json"
    expected = {
        "doc_id": doc_id,
        "pdf_path": str(pdf_path.resolve()),
        "pdf_sha256": sha256_file(pdf_path),
        "extractor": EXTRACTOR_NAME,
        "extractor_version": fitz.VersionBind,
        "page_index_convention": "zero_based_pdf_page_index",
    }
    if pages_path.exists() and metadata_path.exists() and not force:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if any(metadata.get(key) != value for key, value in expected.items()):
            raise ValueError(f"Incompatible page-text cache for {doc_id}; use --force or a new cache namespace")
        pages = read_jsonl(pages_path)
        if metadata["num_pages"] != len(pages) or metadata["page_indices"] != [p["page_idx"] for p in pages]:
            raise ValueError(f"Corrupt page-text cache for {doc_id}")
        return pages, metadata
    document = fitz.open(pdf_path)
    pages = [
        {"doc_id": doc_id, "page_idx": page.number, "text": page.get_text("text", sort=True)}
        for page in document
    ]
    document.close()
    metadata = {
        **expected,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "num_pages": len(pages),
        "page_indices": [page["page_idx"] for page in pages],
        "empty_text_pages": [page["page_idx"] for page in pages if not page["text"].strip()],
        "content_sha256": sha256_text("\n".join(f"{p['page_idx']}\0{p['text']}" for p in pages)),
    }
    write_jsonl(pages_path, pages)
    write_json(metadata_path, metadata)
    return pages, metadata


def chunk_pages(pages: list[dict], tokenizer, chunk_size: int, chunk_overlap: int) -> list[dict]:
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Require chunk_size > chunk_overlap >= 0")
    special_tokens = tokenizer.num_special_tokens_to_add(pair=False)
    content_window = chunk_size - special_tokens
    if content_window <= chunk_overlap:
        raise ValueError("Chunk content window must exceed overlap")
    chunks: list[dict] = []
    for page in pages:
        text = page["text"].strip()
        if not text:
            continue
        token_ids = tokenizer.encode(text, add_special_tokens=False)
        chunk_idx = 0
        start = 0
        while start < len(token_ids):
            end = min(start + content_window, len(token_ids))
            ids = token_ids[start:end]
            if not ids:
                break
            chunk_text = tokenizer.decode(ids, skip_special_tokens=True).strip()
            token_count = len(tokenizer.encode(chunk_text, add_special_tokens=True)) if chunk_text else 0
            # SentencePiece decode -> encode is not perfectly length preserving.
            # Shrink the source-token boundary until the actual model input fits.
            while chunk_text and token_count > chunk_size and end > start + 1:
                end -= 1
                ids = token_ids[start:end]
                chunk_text = tokenizer.decode(ids, skip_special_tokens=True).strip()
                token_count = len(tokenizer.encode(chunk_text, add_special_tokens=True)) if chunk_text else 0
            if chunk_text:
                if token_count > chunk_size:
                    raise AssertionError(f"Chunk exceeds token budget: {token_count} > {chunk_size}")
                chunks.append({
                    "chunk_id": f"{page['doc_id']}:p{page['page_idx']:04d}:c{chunk_idx:04d}",
                    "doc_id": page["doc_id"],
                    "page_idx": page["page_idx"],
                    "chunk_idx": chunk_idx,
                    "text": chunk_text,
                    "token_count": token_count,
                    "content_token_start": start,
                    "content_token_end": end,
                })
                chunk_idx += 1
            if end >= len(token_ids):
                break
            next_start = end - chunk_overlap
            if next_start <= start:
                raise AssertionError("Chunking made no forward progress")
            start = next_start
    return chunks


def chunk_alignment_sha256(chunks: list[dict]) -> str:
    return sha256_text("\n".join(chunk["chunk_id"] for chunk in chunks))
