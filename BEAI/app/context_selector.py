from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from app.schemas import ChunkMetadata


RankedChunk = tuple[ChunkMetadata, float, float]


@dataclass(frozen=True)
class ContextSelection:
    ranked: list[RankedChunk]
    collapsed_children: int
    removed_duplicates: int
    distinct_sections: int


def select_structured_contexts(
    ranked: Iterable[RankedChunk],
    final_k: int,
    *,
    intent: str = "direct",
) -> ContextSelection:
    """Collapse search windows to parents and select a small, non-duplicated context.

    Ranking scores always come from the matching child window.  Parent text is
    used only after retrieval, so long paragraphs do not weaken dense search.
    Legacy chunks without parent metadata remain fully compatible.
    """
    collapsed: list[RankedChunk] = []
    parent_keys: set[tuple[int, str]] = set()
    content_keys: set[str] = set()
    collapsed_children = 0
    removed_duplicates = 0

    for metadata, dense_score, rank_score in ranked:
        extra = metadata.extra or {}
        parent_value = extra.get("parentId")
        if parent_value is None:
            parent_value = extra.get("parentIndex")
        if parent_value is None:
            parent_value = metadata.chunkIndex
        parent_id = str(parent_value)
        parent_key = (int(metadata.documentId), parent_id)
        if parent_key in parent_keys:
            collapsed_children += 1
            continue

        parent_content = str(extra.get("parentContent") or metadata.content or metadata.excerpt or "").strip()
        normalized = _content_key(parent_content)
        if normalized and normalized in content_keys:
            removed_duplicates += 1
            continue

        parent_keys.add(parent_key)
        if normalized:
            content_keys.add(normalized)
        page_numbers = _page_numbers(metadata)
        parent_extra = {
            **extra,
            "matchedChildIndex": metadata.chunkIndex,
            "matchedChildContent": metadata.content or metadata.excerpt or "",
            "pageNumbers": page_numbers,
            "granularity": "parent",
        }
        parent = metadata.model_copy(update={
            "layoutType": _parent_layout(metadata.layoutType),
            "content": parent_content,
            "excerpt": _excerpt(parent_content),
            "pageNumber": page_numbers[0] if page_numbers else metadata.pageNumber,
            "extra": parent_extra,
        })
        collapsed.append((parent, float(dense_score), float(rank_score)))

    final_k = max(1, int(final_k))
    # Preserve relevance order. Query routing already expands candidate/final K
    # for broad questions; forced section reordering reduced QASPER Answer-F1.
    selected = collapsed[:final_k]
    distinct_sections = len({_section_identity(item[0]) for item in selected})
    return ContextSelection(selected, collapsed_children, removed_duplicates, distinct_sections)


def _page_numbers(metadata: ChunkMetadata) -> list[int]:
    raw = (metadata.extra or {}).get("pageNumbers") or [metadata.pageNumber]
    pages: list[int] = []
    for value in raw:
        try:
            page = int(value)
        except (TypeError, ValueError):
            continue
        if page not in pages:
            pages.append(page)
    return pages


def _section_identity(metadata: ChunkMetadata) -> tuple[int, str]:
    section = metadata.sectionKey or ""
    if not section:
        pages = _page_numbers(metadata)
        section = f"page:{pages[0]}" if pages else f"chunk:{metadata.chunkIndex}"
    return int(metadata.documentId), section


def _content_key(value: str) -> str:
    return re.sub(r"\W+", " ", value.casefold(), flags=re.UNICODE).strip()


def _parent_layout(value: str) -> str:
    clean = str(value or "paragraph").removesuffix("_child")
    return clean if clean.endswith("_parent") else f"{clean}_parent"


def _excerpt(value: str, limit: int = 500) -> str:
    return re.sub(r"\s+", " ", value).strip()[:limit]
