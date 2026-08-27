from __future__ import annotations

from .config import P1, RRF


def validate_full_row(row: dict) -> None:
    count = int(row["page_count"])
    pages = [int(page) for page in row["ordered_pages"]]
    if len(pages) != count or len(set(pages)) != count or sorted(pages) != list(range(count)):
        raise ValueError(f"Invalid full page ranking: {row.get('sample_id')}")
    if len(row.get("scores", [])) != count:
        raise ValueError(f"Score/page length mismatch: {row.get('sample_id')}")


def equal_rrf(bge: list[int], colpali: list[int]) -> tuple[list[int], list[float]]:
    if len(bge) != len(colpali) or set(bge) != set(colpali):
        raise ValueError("RRF rankings must cover the same pages")
    br = {page: rank for rank, page in enumerate(bge, start=1)}
    cr = {page: rank for rank, page in enumerate(colpali, start=1)}
    score = {page: 1.0 / (RRF["k"] + br[page]) + 1.0 / (RRF["k"] + cr[page]) for page in bge}
    pages = sorted(bge, key=lambda page: (-score[page], min(br[page], cr[page]), page))
    return pages, [score[page] for page in pages]


def protected_p1(colpali: list[int], bge: list[int]) -> dict:
    if len(colpali) != len(bge) or set(colpali) != set(bge):
        raise ValueError("P1 rankings must cover the same pages")
    budget = min(P1["selected_budget"], len(colpali))
    protected = colpali[: min(P1["protected_colpali_pages"], len(colpali))]
    selected = list(protected)
    bge_added = []
    for page in bge:
        if len(selected) >= budget:
            break
        if page not in selected:
            selected.append(page)
            bge_added.append(page)
    fallback = []
    for page in colpali:
        if len(selected) >= budget:
            break
        if page not in selected:
            selected.append(page)
            fallback.append(page)
    full = selected + [page for page in colpali if page not in selected]
    if len(full) != len(colpali) or len(set(full)) != len(full):
        raise AssertionError("P1 lost or duplicated a page")
    return {"selected_pages": selected, "full_pages": full, "protected_pages": protected,
            "bge_added_pages": bge_added, "fallback_pages": fallback}


def s3(text_available: bool, colpali: list[int], p1: list[int]) -> list[int]:
    if len(colpali) != len(p1) or set(colpali) != set(p1):
        raise ValueError("S3 branch rankings disagree on page universe")
    return list(p1 if text_available else colpali)

