from __future__ import annotations


def page_order(row: dict) -> list[int]:
    return [int(item["page_idx"]) for item in row["ranking"]]


def validate_full_ranking(row: dict) -> None:
    count = int(row["page_count"])
    ranking = row["ranking"]
    if len(ranking) != count:
        raise ValueError(f"Incomplete ranking for {row['sample_id']}")
    if [int(item["rank"]) for item in ranking] != list(range(1, count + 1)):
        raise ValueError(f"Noncanonical ranks for {row['sample_id']}")
    if sorted(int(item["page_idx"]) for item in ranking) != list(range(count)):
        raise ValueError(f"Invalid page coverage for {row['sample_id']}")


def construct_protected(colpali_pages: list[int], bge_pages: list[int], page_count: int,
                        protected_k: int = 3, total_budget: int = 5) -> dict:
    expected = set(range(page_count))
    if len(colpali_pages) != page_count or set(colpali_pages) != expected:
        raise ValueError("ColPali must be a complete unique document ranking")
    if len(bge_pages) != page_count or set(bge_pages) != expected:
        raise ValueError("BGE must be a complete unique document ranking")
    budget = min(total_budget, page_count)
    protected = colpali_pages[:min(protected_k, page_count)]
    selected = list(protected)
    bge_added = []
    for page in bge_pages:
        if len(selected) >= budget:
            break
        if page not in selected:
            selected.append(page)
            bge_added.append(page)
    fallback = []
    for page in colpali_pages:
        if len(selected) >= budget:
            break
        if page not in selected:
            selected.append(page)
            fallback.append(page)
    tail = [page for page in colpali_pages if page not in selected]
    full = selected + tail
    if len(full) != page_count or len(set(full)) != page_count or set(full) != expected:
        raise AssertionError("P1 full ranking must contain every document page exactly once")
    if full[:len(protected)] != protected:
        raise AssertionError("Protected ColPali prefix changed")
    return {"protected_top3": protected, "bge_added_pages": bge_added,
            "fallback_pages": fallback, "p1_top5": selected, "full_pages": full}


def build_full_items(result: dict, colpali_pages: list[int], bge_pages: list[int]) -> list[dict]:
    c_rank = {page: rank for rank, page in enumerate(colpali_pages, 1)}
    b_rank = {page: rank for rank, page in enumerate(bge_pages, 1)}
    protected = set(result["protected_top3"])
    added = set(result["bge_added_pages"])
    fallback = set(result["fallback_pages"])
    items = []
    for rank, page in enumerate(result["full_pages"], 1):
        source = "colpali_protected" if page in protected else "bge_expansion" if page in added else "colpali_fallback" if page in fallback else "colpali_tail"
        items.append({"page_idx": page, "rank": rank, "selection_source": source,
                      "colpali_rank": c_rank[page], "bge_rank": b_rank[page]})
    return items

