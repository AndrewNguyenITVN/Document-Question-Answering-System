from __future__ import annotations

import hashlib
import json
from pathlib import Path

import fitz


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_pdf(pdf_path: Path, doc_id: str, pages_root: Path, dpi: int = 144, force: bool = False) -> dict:
    out_dir = pages_root / doc_id
    metadata_path = out_dir / "metadata.json"
    source_hash = sha256_file(pdf_path)
    if metadata_path.exists() and not force:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("source_sha256") == source_hash and all(
            (out_dir / page["image_path"]).is_file() for page in metadata["pages"]
        ):
            return metadata

    out_dir.mkdir(parents=True, exist_ok=True)
    document = fitz.open(pdf_path)
    mapping = []
    for page_idx, page in enumerate(document):
        name = f"page_{page_idx:04d}.png"
        pixmap = page.get_pixmap(dpi=dpi, alpha=False)
        pixmap.save(out_dir / name)
        mapping.append({"doc_id": doc_id, "page_idx": page_idx, "image_path": name})
    metadata = {
        "doc_id": doc_id,
        "source_pdf": str(pdf_path.resolve()),
        "source_sha256": source_hash,
        "dpi": dpi,
        "number_of_pages": len(mapping),
        "page_index_convention": "zero-based PDF page index",
        "pages": mapping,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def load_page_metadata(doc_id: str, pages_root: Path) -> dict:
    path = pages_root / doc_id / "metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    for expected, page in enumerate(metadata["pages"]):
        if page["page_idx"] != expected:
            raise ValueError(f"Non-contiguous page mapping in {path}")
        expected_name = f"page_{expected:04d}.png"
        if page["image_path"] != expected_name:
            raise ValueError(f"page_idx={expected} does not map to {expected_name}")
    return metadata


def page_image_path(doc_id: str, page_idx: int, pages_root: Path) -> Path:
    metadata = load_page_metadata(doc_id, pages_root)
    page = metadata["pages"][page_idx]
    path = (pages_root / doc_id / page["image_path"]).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    return path

