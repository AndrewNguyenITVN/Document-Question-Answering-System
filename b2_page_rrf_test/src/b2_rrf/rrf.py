from __future__ import annotations

import time
import tracemalloc


def canonical_page_key(doc_id: str, page_idx: int) -> tuple[str, int]:
    if not doc_id or page_idx < 0:
        raise ValueError("Canonical page key requires non-empty doc_id and non-negative page_idx")
    return doc_id, int(page_idx)


def validate_ranking(row: dict) -> dict[tuple[str, int], int]:
    doc_id = row["doc_id"]
    page_count = int(row["page_count"])
    ranking = row["ranking"]
    if len(ranking) != page_count:
        raise ValueError(f"Ranking depth/page count mismatch for {row['sample_id']}")
    rank_map: dict[tuple[str, int], int] = {}
    for expected_rank, item in enumerate(ranking, 1):
        page_idx, rank = int(item["page_idx"]), int(item["rank"])
        if rank != expected_rank:
            raise ValueError("Ranks must be contiguous and 1-based")
        if not 0 <= page_idx < page_count:
            raise ValueError(f"Invalid page_idx={page_idx} for page_count={page_count}")
        key = canonical_page_key(doc_id, page_idx)
        if key in rank_map:
            raise ValueError(f"Duplicate page entry: {key}")
        rank_map[key] = rank
    return rank_map


def rrf_component(rank: int | None, k_rrf: int, weight: float) -> float:
    if rank is None:
        return 0.0
    if rank < 1:
        raise ValueError("RRF ranks are 1-based")
    return weight / (k_rrf + rank)


def fuse_rankings(bge_row: dict, colpali_row: dict, k_rrf: int = 60, weight_bge: float = 1.0, weight_colpali: float = 1.0) -> dict:
    if bge_row["sample_id"] != colpali_row["sample_id"] or bge_row["doc_id"] != colpali_row["doc_id"]:
        raise ValueError("BGE/ColPali sample or document mismatch")
    if bge_row["question"] != colpali_row["question"]:
        raise ValueError("BGE/ColPali question mismatch")
    if bge_row["page_count"] != colpali_row["page_count"]:
        raise ValueError("BGE/ColPali document page-count mismatch")
    bge_ranks = validate_ranking(bge_row)
    colpali_ranks = validate_ranking(colpali_row)
    keys = set(bge_ranks) | set(colpali_ranks)
    if len(keys) != int(bge_row["page_count"]):
        raise ValueError("Full rankings do not cover the canonical document page set")
    started = time.perf_counter()
    fused = []
    for key in keys:
        _, page_idx = key
        bge_rank, colpali_rank = bge_ranks.get(key), colpali_ranks.get(key)
        bge_component = rrf_component(bge_rank, k_rrf, weight_bge)
        colpali_component = rrf_component(colpali_rank, k_rrf, weight_colpali)
        fused.append({
            "page_idx": page_idx,
            "rrf_score": bge_component + colpali_component,
            "bge_rank": bge_rank,
            "colpali_rank": colpali_rank,
            "bge_rrf_component": bge_component,
            "colpali_rrf_component": colpali_component,
            "best_individual_rank": min(rank for rank in (bge_rank, colpali_rank) if rank is not None),
        })
    fused.sort(key=lambda item: (-item["rrf_score"], item["best_individual_rank"], item["page_idx"]))
    for rank, item in enumerate(fused, 1):
        item["rank"] = rank
    fusion_ms = (time.perf_counter() - started) * 1000
    return {
        "sample_id": bge_row["sample_id"],
        "doc_id": bge_row["doc_id"],
        "question": bge_row["question"],
        "raw_gold_pages": list(bge_row["raw_gold_pages"]),
        "audited_gold_pages": list(bge_row["audited_gold_pages"]),
        "evidence_sources": list(bge_row.get("evidence_sources", [])),
        "rrf_k": k_rrf,
        "weight_bge": weight_bge,
        "weight_colpali": weight_colpali,
        "bge_ranking_depth": len(bge_ranks),
        "colpali_ranking_depth": len(colpali_ranks),
        "bge_top5": [item["page_idx"] for item in bge_row["ranking"][:5]],
        "colpali_top5": [item["page_idx"] for item in colpali_row["ranking"][:5]],
        "retrieved_pages": [item["page_idx"] for item in fused[:5]],
        "fused_top5": fused[:5],
        "fusion_ms": round(fusion_ms, 6),
    }


def fuse_population(bge_rows: list[dict], colpali_rows: list[dict]) -> tuple[list[dict], dict]:
    if [row["sample_id"] for row in bge_rows] != [row["sample_id"] for row in colpali_rows]:
        raise ValueError("BGE/ColPali ranking sample IDs or order differ")
    tracemalloc.start()
    load_complete = time.perf_counter()
    rows = [fuse_rankings(bge, colpali) for bge, colpali in zip(bge_rows, colpali_rows)]
    total_ms = (time.perf_counter() - load_complete) * 1000
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    fusion_times = [row["fusion_ms"] for row in rows]
    telemetry = {
        "phase": "cpu_page_level_rrf_only",
        "queries": len(rows),
        "total_fusion_ms": total_ms,
        "average_fusion_ms": sum(fusion_times) / len(fusion_times),
        "max_fusion_ms": max(fusion_times),
        "python_tracemalloc_peak_mb": peak_bytes / 1024**2,
        "gpu_used": False,
    }
    return rows, telemetry

