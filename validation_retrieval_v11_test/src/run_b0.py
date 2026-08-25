from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import CACHE, DATASET_ROOT, OUTPUTS, WORKSPACE, load_population, write_json, write_jsonl

sys.path.insert(0, str(WORKSPACE / "b0_bge_m3_test" / "src"))
from b0_bge.bge_runtime import (BGERuntime, aggregate_max_page_scores,
                                cuda_telemetry, index_documents,
                                load_document_cache)

MODEL = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
CHUNK_SIZE = 512
OVERLAP = 64


@dataclass(frozen=True)
class Sample:
    sample_id: str
    doc_id: str
    question: str
    raw_gold_pages: list[int]
    audited_gold_pages: list[int]
    evidence_sources: list[str]


def samples() -> list[Sample]:
    return [Sample(row["sample_id"], row["doc_id"], row["question"], row["raw_evidence_pages"],
                   row["audited_evidence_pages"], row["evidence_sources"]) for row in load_population()]


def index() -> None:
    result = index_documents(samples(), DATASET_ROOT, CACHE / "b0", MODEL, REVISION,
                             CHUNK_SIZE, OVERLAP, batch_size=2, force=False)
    write_json(OUTPUTS / "b0_index_telemetry.json", result)
    print(json.dumps({"documents": len(result["documents"]), "chunks": result["number_of_chunks"],
                      "resource": cuda_telemetry()}, indent=2))


def retrieve() -> None:
    population = samples()
    runtime = BGERuntime(MODEL, REVISION)
    expected = {"model_name": MODEL, "model_revision": REVISION, "chunk_size": CHUNK_SIZE,
                "chunk_overlap": OVERLAP, "normalized": True,
                "similarity": "dot_product_of_l2_normalized_dense_vectors", "page_aggregation": "max"}
    caches = {doc: load_document_cache(CACHE / "b0", doc, {**expected, "doc_id": doc})
              for doc in dict.fromkeys(sample.doc_id for sample in population)}
    import time
    import torch
    rows, times = [], []
    for number, sample in enumerate(population, 1):
        embeddings, chunks, metadata = caches[sample.doc_id]
        started = time.perf_counter()
        query = runtime.encode([sample.question], batch_size=1, max_length=CHUNK_SIZE)[0]
        scores = embeddings @ torch.from_numpy(query).float()
        ranking = aggregate_max_page_scores(scores, chunks)
        elapsed = (time.perf_counter() - started) * 1000
        times.append(elapsed)
        rows.append({"sample_id": sample.sample_id, "doc_id": sample.doc_id, "question": sample.question,
                     "raw_gold_pages": sample.raw_gold_pages, "audited_gold_pages": sample.audited_gold_pages,
                     "evidence_sources": sample.evidence_sources, "page_count": metadata["num_pages"],
                     "ranking": ranking, "retrieved_pages": [item["page_idx"] for item in ranking[:5]],
                     "retrieval_ms": round(elapsed, 3)})
        write_jsonl(OUTPUTS / "b0_bge_full_rankings.jsonl", rows)
        print(json.dumps({"progress": f"{number}/150", "sample_id": sample.sample_id,
                          "top5": rows[-1]["retrieved_pages"]}))
    write_json(OUTPUTS / "b0_query_telemetry.json", {"queries": len(rows),
               "average_retrieval_ms": sum(times)/len(times), "max_retrieval_ms": max(times),
               **cuda_telemetry()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=("index", "retrieve"))
    {"index": index, "retrieve": retrieve}[parser.parse_args().command]()

