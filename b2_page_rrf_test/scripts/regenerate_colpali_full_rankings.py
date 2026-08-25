from __future__ import annotations

import json
import statistics
from pathlib import Path

import torch

from b1_m3docrag.colpali_runtime import ColPaliRuntime
from b1_m3docrag.config import COLPALI_ADAPTER, COLPALI_BACKBONE, EMBEDDINGS_ROOT, PAGES_ROOT
from b1_m3docrag.io_utils import read_jsonl, write_jsonl


WORKSPACE = Path(__file__).resolve().parents[2]
B1 = WORKSPACE / "b1_m3docrag_test"
OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    registry = json.loads((B1 / "audit" / "smoke50_page_corrections.json").read_text(encoding="utf-8"))
    frozen_rows = read_jsonl(B1 / "outputs" / "smoke50_retrieval.jsonl")
    frozen = {row["sample_id"]: row for row in frozen_rows}
    eligible_ids = [sid for sid, audit in registry["samples"].items() if audit.get("include_in_retrieval_metrics") and audit.get("resolved_pages")]
    runtime = ColPaliRuntime(COLPALI_BACKBONE, COLPALI_ADAPTER)
    rows, times = [], []
    for sid in eligible_ids:
        audit, source = registry["samples"][sid], frozen[sid]
        metadata = json.loads((EMBEDDINGS_ROOT / source["doc_id"] / "metadata.json").read_text(encoding="utf-8"))
        page_count = int(metadata["number_of_pages"])
        results, elapsed = runtime.retrieve(source["question"], source["doc_id"], PAGES_ROOT, EMBEDDINGS_ROOT, page_count)
        if [item["page_idx"] for item in results[:5]] != source["retrieved_pages"]:
            raise ValueError(f"Regenerated ColPali top-5 differs from frozen B1 for {sid}")
        if {item["page_idx"] for item in results} != set(range(page_count)):
            raise ValueError(f"ColPali full ranking is incomplete for {sid}")
        rows.append({
            "sample_id": sid, "doc_id": source["doc_id"], "question": source["question"],
            "raw_gold_pages": list(audit["raw_pages"]), "audited_gold_pages": list(audit["resolved_pages"]),
            "evidence_sources": list(source.get("evidence_sources", [])), "page_count": page_count,
            "ranking": results, "ranking_ms": elapsed, "top5_matches_frozen": True,
            "regeneration": "query encoding + M3DocRAG processor.score_multi_vector MaxSim from frozen page embeddings",
        })
        times.append(elapsed)
    write_jsonl(OUTPUTS / "b2_colpali_full_rankings.jsonl", rows)
    write_json(OUTPUTS / "b2_colpali_ranking_telemetry.json", {
        "phase": "ColPali ranking regeneration from frozen page embeddings", "queries": len(rows),
        "average_ms": statistics.fmean(times), "max_ms": max(times),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "max_cuda_memory_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2 if torch.cuda.is_available() else 0.0,
        "max_cuda_memory_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2 if torch.cuda.is_available() else 0.0,
    })
    print(json.dumps({"samples": len(rows), "depths": sorted({row["page_count"] for row in rows}), "top5_matches_frozen": True}, indent=2))


if __name__ == "__main__":
    main()

