"""Audit losslessness of table text/JSON representations on local benchmark PDFs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.document_processor import DocumentProcessor


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--max-tables", type=int, default=25)
    args = parser.parse_args()
    tables = cells = represented = 0
    files = set()
    for path in sorted(args.directory.glob("*.pdf")):
        if tables >= args.max_tables:
            break
        document = fitz.open(path)
        try:
            for page in document:
                if tables >= args.max_tables:
                    break
                if not hasattr(page, "find_tables"):
                    continue
                try:
                    found = page.find_tables()
                except Exception:
                    continue
                for table in getattr(found, "tables", []) or []:
                    rows = DocumentProcessor._normalize_table_rows(table.extract())
                    if len(rows) < 2:
                        continue
                    records = DocumentProcessor._table_to_records(rows)
                    embedding_text = DocumentProcessor._table_to_embedding_text(rows)
                    source_values = [cell for row in rows[1:] for cell in row if cell]
                    cells += len(source_values)
                    represented += sum(value in embedding_text for value in source_values)
                    assert len(records) == len(rows) - 1
                    tables += 1
                    files.add(path.name)
                    if tables >= args.max_tables:
                        break
        finally:
            document.close()
    print(json.dumps({
        "pdfs": len(files),
        "tables": tables,
        "nonEmptyBodyCells": cells,
        "cellsRetainedInEmbeddingText": represented,
        "cellRetention": round(represented / cells, 4) if cells else None,
    }, indent=2))


if __name__ == "__main__":
    main()
