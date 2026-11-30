from app.llm import format_context_chunk, reader_context_text, select_matched_child_text
from app.schemas import ChunkMetadata


def test_long_parent_keeps_dense_matched_child_visible() -> None:
    parent = "prefix " * 200 + "THE MATCHED DEPLOYMENT COMMAND" + " suffix" * 200

    selected = select_matched_child_text(parent, "THE MATCHED DEPLOYMENT COMMAND", 180)

    assert len(selected) <= 180
    assert "THE MATCHED DEPLOYMENT COMMAND" in selected


def test_legacy_context_keeps_prefix_behavior() -> None:
    selected = select_matched_child_text("abcdefghij", "", 5)
    assert selected == "abcde"


def test_citation_context_is_the_text_shown_to_the_reader() -> None:
    parent = "intro " * 300 + "THE CITED SENTENCE." + " outro" * 300
    metadata = ChunkMetadata(userId="1", documentId=1, documentName="a.pdf", pageNumber=2, chunkIndex=0,
                             layoutType="text", filePath="a.pdf",
                             excerpt=parent[:500], content=parent,
                             extra={"matchedChildContent": "THE CITED SENTENCE."})

    context = reader_context_text(metadata, 400)

    assert "THE CITED SENTENCE." in context
    assert format_context_chunk(1, metadata, 0.5, 400).endswith("Text:\n" + context)
