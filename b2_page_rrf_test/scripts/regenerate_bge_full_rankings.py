from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

import torch

from b0_bge.bge_runtime import BGERuntime, aggregate_max_page_scores, cuda_telemetry, load_document_cache
from b0_bge.config import CACHE_ROOT, CHUNK_OVERLAP, CHUNK_SIZE, MODEL_NAME, MODEL_REVISION
from b0_bge.io_utils import read_jsonl, write_json, write_jsonl
from b0_bge.population import load_audited_population


WORKSPACE = Path(__file__).resolve().parents[2]
B0 = WORKSPACE / "b0_bge_m3_test"
B1 = WORKSPACE / "b1_m3docrag_test"
OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"


def main() -> None:
    samples = load_audited_population(B1 / "audit" / "smoke50_page_corrections.json", B1 / "outputs" / "smoke50_retrieval.jsonl")
    frozen = {row["sample_id"]: row for row in read_jsonl(B0 / "outputs" / "b0_bge_retrieval.jsonl")}
    runtime = BGERuntime(MODEL_NAME, MODEL_REVISION)
    expected = {"model_name": MODEL_NAME, "model_revision": MODEL_REVISION, "chunk_size": CHUNK_SIZE, "chunk_overlap": CHUNK_OVERLAP, "normalized": True, "similarity": "dot_product_of_l2_normalized_dense_vectors", "page_aggregation": "max"}
    caches = {doc_id: load_document_cache(CACHE_ROOT, doc_id, {**expected, "doc_id": doc_id}) for doc_id in dict.fromkeys(sample.doc_id for sample in samples)}
    rows, times = [], []
    for sample in samples:
        embeddings, chunks, metadata = caches[sample.doc_id]
        started = time.perf_counter()
        query = runtime.encode([sample.question], batch_size=1, max_length=CHUNK_SIZE)[0]
        scores = embeddings @ torch.from_numpy(query).float()
        ranking = aggregate_max_page_scores(scores, chunks)
        elapsed = (time.perf_counter() - started) * 1000
        if len(ranking) != metadata["num_pages"]:
            raise ValueError(f"BGE full ranking misses pages for {sample.doc_id}")
        top5 = [item["page_idx"] for item in ranking[:5]]
        if top5 != frozen[sample.sample_id]["retrieved_pages"]:
            raise ValueError(f"Regenerated BGE top-5 differs from frozen B0 for {sample.sample_id}")
        rows.append({**sample.to_dict(), "page_count": metadata["num_pages"], "ranking": ranking, "ranking_ms": elapsed, "top5_matches_frozen": True, "regeneration": "query encoding + exact dense scoring from frozen chunk embeddings"})
        times.append(elapsed)
    write_jsonl(OUTPUTS / "b2_bge_full_rankings.jsonl", rows)
    write_json(OUTPUTS / "b2_bge_ranking_telemetry.json", {"phase": "BGE ranking regeneration from frozen embeddings", "queries": len(rows), "average_ms": statistics.fmean(times), "max_ms": max(times), "model_load_ms": runtime.load_ms, **cuda_telemetry()})
    print(json.dumps({"samples": len(rows), "depths": sorted({row["page_count"] for row in rows}), "top5_matches_frozen": True}, indent=2))


if __name__ == "__main__":
    main()

