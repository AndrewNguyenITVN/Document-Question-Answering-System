from app.context_selector import select_structured_contexts
from app.schemas import ChunkMetadata


def chunk(index: int, child: str, parent: str, parent_id: str, section: str) -> ChunkMetadata:
    return ChunkMetadata(
        userId="1",
        documentId=9,
        documentName="guide.md",
        pageNumber=1,
        chunkIndex=index,
        layoutType="markdown_paragraph_child",
        excerpt=child,
        content=child,
        filePath="guide.md",
        sectionKey=section,
        extra={
            "parentId": parent_id,
            "parentContent": parent,
            "pageNumbers": [1],
        },
    )


def test_collapses_children_to_parent_and_keeps_matching_chunk_identity() -> None:
    first = chunk(4, "install command", "Install the service with command X.", "p1", "install")
    overlap = chunk(5, "command X", "Install the service with command X.", "p1", "install")

    result = select_structured_contexts([(first, 0.9, 0.9), (overlap, 0.8, 0.8)], 5)

    assert len(result.ranked) == 1
    assert result.collapsed_children == 1
    parent = result.ranked[0][0]
    assert parent.chunkIndex == 4
    assert parent.content == "Install the service with command X."
    assert parent.extra["matchedChildIndex"] == 4
    assert parent.extra["matchedChildContent"] == "install command"
    assert parent.extra["granularity"] == "parent"


def test_multi_evidence_selection_preserves_relevance_order() -> None:
    ranked = [
        (chunk(1, "a", "A", "p1", "same"), 0.9, 0.9),
        (chunk(2, "b", "B", "p2", "same"), 0.8, 0.8),
        (chunk(3, "c", "C", "p3", "same"), 0.7, 0.7),
        (chunk(4, "d", "D", "p4", "other"), 0.6, 0.6),
    ]

    result = select_structured_contexts(ranked, 4, intent="comparison")

    assert [item[0].chunkIndex for item in result.ranked[:3]] == [1, 2, 3]
    assert result.distinct_sections == 2
