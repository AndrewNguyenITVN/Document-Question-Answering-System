from types import SimpleNamespace

from app.document_processor import DocumentProcessor
from app.schemas import ProcessDocumentRequest


def processor() -> DocumentProcessor:
    return DocumentProcessor(SimpleNamespace(
        ocr_min_text_chars=20,
        ocr_lang="en",
        ocr_device="cpu",
    ))


def test_markdown_ingest_preserves_structure_and_parent_metadata(tmp_path) -> None:
    markdown = tmp_path / "runbook.md"
    markdown.write_text(
        "# Deployment\n\nInstall the service and verify health.\n\n"
        "## Commands\n\n```bash\ndocker compose up -d\ncurl /health\n```\n\n"
        "- Check logs\n- Check metrics\n",
        encoding="utf-8",
    )
    service = processor()
    try:
        pages, chunks, metadata = service.process(ProcessDocumentRequest(
            documentId=3,
            userId=2,
            filePath=str(markdown),
            filename="runbook.md",
            contentType="text/markdown",
        ))
    finally:
        service.ocr.close()

    assert len(pages) == 1
    assert {item.layoutType for item in metadata} >= {
        "markdown_heading_child",
        "markdown_paragraph_child",
        "markdown_code_child",
        "markdown_list_child",
    }
    command = next(item for item in metadata if item.layoutType == "markdown_code_child")
    assert command.headingPath == ["Deployment", "Commands"]
    assert command.extra["parentContent"].startswith("```bash")
    assert command.extra["anchor"] == "commands"
    assert chunks[command.chunkIndex].textContent == command.extra["parentContent"]


def test_long_parent_is_split_into_overlapping_search_windows() -> None:
    service = processor()
    try:
        windows = service._split_search_windows("alpha beta " * 180, max_chars=220, overlap_chars=40)
    finally:
        service.ocr.close()

    assert len(windows) > 2
    assert all(len(item) <= 222 for item in windows)
    assert "alpha" in windows[0] and "alpha" in windows[1]
