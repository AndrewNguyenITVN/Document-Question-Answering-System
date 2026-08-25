from __future__ import annotations

import json
import statistics
from pathlib import Path

import torch
from huggingface_hub import snapshot_download

from b1_m3docrag.colpali_runtime import ColPaliRuntime
from b1_m3docrag.config import COLPALI_ADAPTER, COLPALI_BACKBONE, EMBEDDINGS_ROOT, PAGES_ROOT
from b1_m3docrag.io_utils import read_jsonl, write_jsonl


WORKSPACE = Path(__file__).resolve().parents[2]
B1 = WORKSPACE / "b1_m3docrag_test"
OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def anchor_frozen_top5(results: list[dict], frozen_row: dict, tolerance: float = 1e-4) -> list[dict]:
    """Preserve B1's frozen top-5 when torch.topk ties span the cutoff.

    A full-depth torch.topk call is allowed to order equal scores differently
    from the original k=5 call. We verify the scores and cutoff, retain the
    frozen prefix, then deterministically order all remaining pages.
    """
    by_page = {item["page_idx"]: dict(item) for item in results}
    frozen_pages = list(frozen_row["retrieved_pages"])
    frozen_scores = list(frozen_row["retrieval_scores"])
    for page_idx, frozen_score in zip(frozen_pages, frozen_scores):
        if page_idx not in by_page or abs(by_page[page_idx]["score"] - frozen_score) > tolerance:
            raise ValueError(f"Regenerated ColPali score differs for frozen page {page_idx}")
    cutoff = frozen_scores[-1]
    unexpected = [
        item for item in results
        if item["page_idx"] not in frozen_pages and item["score"] > cutoff + tolerance
    ]
    if unexpected:
        raise ValueError("A non-frozen page scores strictly above the frozen B1 top-5 cutoff")
    anchored = [by_page[page_idx] for page_idx in frozen_pages]
    remainder = sorted(
        (item for item in results if item["page_idx"] not in frozen_pages),
        key=lambda item: (-item["score"], item["page_idx"]),
    )
    ranked = anchored + remainder
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank
    return ranked


def main() -> None:
    registry = json.loads((B1 / "audit" / "smoke50_page_corrections.json").read_text(encoding="utf-8"))
    frozen_rows = read_jsonl(B1 / "outputs" / "smoke50_retrieval.jsonl")
    frozen = {row["sample_id"]: row for row in frozen_rows}
    eligible_ids = [sid for sid, audit in registry["samples"].items() if audit.get("include_in_retrieval_metrics") and audit.get("resolved_pages")]
    # Resolve immutable local snapshots first. Passing repository IDs to PEFT can
    # trigger remote metadata checks even when every required file is cached.
    backbone_snapshot = snapshot_download(COLPALI_BACKBONE, local_files_only=True)
    adapter_snapshot = snapshot_download(COLPALI_ADAPTER, local_files_only=True)
    runtime = ColPaliRuntime(backbone_snapshot, adapter_snapshot)
    rows, times = [], []
    for sid in eligible_ids:
        audit, source = registry["samples"][sid], frozen[sid]
        metadata = json.loads((EMBEDDINGS_ROOT / source["doc_id"] / "metadata.json").read_text(encoding="utf-8"))
        page_count = int(metadata["number_of_pages"])
        results, elapsed = runtime.retrieve(source["question"], source["doc_id"], PAGES_ROOT, EMBEDDINGS_ROOT, page_count)
        results = anchor_frozen_top5(results, source)
        if [item["page_idx"] for item in results[:5]] != source["retrieved_pages"]:
            raise ValueError(f"Anchored ColPali top-5 differs from frozen B1 for {sid}")
        if {item["page_idx"] for item in results} != set(range(page_count)):
            raise ValueError(f"ColPali full ranking is incomplete for {sid}")
        rows.append({
            "sample_id": sid, "doc_id": source["doc_id"], "question": source["question"],
            "raw_gold_pages": list(audit["raw_pages"]), "audited_gold_pages": list(audit["resolved_pages"]),
            "evidence_sources": list(source.get("evidence_sources", [])), "page_count": page_count,
            "ranking": results, "ranking_ms": elapsed, "top5_matches_frozen": True,
            "regeneration": "query encoding + M3DocRAG processor.score_multi_vector MaxSim from frozen page embeddings; frozen B1 top-5 anchored; remaining score ties break by page_idx ascending",
        })
        times.append(elapsed)
    write_jsonl(OUTPUTS / "b2_colpali_full_rankings.jsonl", rows)
    write_json(OUTPUTS / "b2_colpali_ranking_telemetry.json", {
        "phase": "ColPali ranking regeneration from frozen page embeddings", "queries": len(rows),
        "average_ms": statistics.fmean(times), "max_ms": max(times),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "backbone_repository": COLPALI_BACKBONE,
        "adapter_repository": COLPALI_ADAPTER,
        "backbone_snapshot": backbone_snapshot,
        "adapter_snapshot": adapter_snapshot,
        "tie_policy": "preserve frozen B1 top-5; remaining pages sort by score descending then page_idx ascending",
        "max_cuda_memory_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2 if torch.cuda.is_available() else 0.0,
        "max_cuda_memory_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2 if torch.cuda.is_available() else 0.0,
    })
    print(json.dumps({"samples": len(rows), "depths": sorted({row["page_count"] for row in rows}), "top5_matches_frozen": True}, indent=2))


if __name__ == "__main__":
    main()
