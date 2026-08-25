from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import CACHE, DATASET_ROOT, OUTPUTS, WORKSPACE, load_population, write_json, write_jsonl

sys.path.insert(0, str(WORKSPACE / "b0_bge_m3_test" / "src"))
import torch

from b0_bge.bge_runtime import (BGERuntime, aggregate_max_page_scores,
                                cuda_telemetry, load_document_cache)
from b0_bge.io_utils import read_jsonl, safe_doc_id
from b0_bge.text_index import chunk_alignment_sha256, chunk_pages, extract_pages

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
    runtime = BGERuntime(MODEL, REVISION)
    doc_ids = list(dict.fromkeys(sample.doc_id for sample in samples()))
    documents_dir = (DATASET_ROOT / "documents").resolve()
    stage_started = time.perf_counter()
    documents, total_chunks, total_encode_seconds = [], 0, 0.0
    for number, doc_id in enumerate(doc_ids, 1):
        pdf_path = (documents_dir / doc_id).resolve()
        if pdf_path.parent != documents_dir or not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)
        pages, page_metadata = extract_pages(pdf_path, doc_id, CACHE / "b0", force=False)
        chunks = chunk_pages(pages, runtime.tokenizer, CHUNK_SIZE, OVERLAP)
        target = CACHE / "b0" / "bge" / safe_doc_id(doc_id)
        embeddings_path, chunks_path, metadata_path = (
            target / "embeddings.pt", target / "chunks.jsonl", target / "metadata.json")
        expected = {
            "doc_id": doc_id, "model_name": MODEL, "model_revision": REVISION,
            "chunk_size": CHUNK_SIZE, "chunk_overlap": OVERLAP, "normalized": True,
            "similarity": "dot_product_of_l2_normalized_dense_vectors",
            "page_aggregation": "max", "chunk_alignment_sha256": chunk_alignment_sha256(chunks),
        }
        reused, encode_seconds = False, 0.0
        if embeddings_path.exists() and chunks_path.exists() and metadata_path.exists():
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if any(metadata.get(key) != value for key, value in expected.items()):
                raise ValueError(f"Incompatible BGE cache for {doc_id}")
            tensor = torch.load(embeddings_path, map_location="cpu", weights_only=True)
            cached_chunks = read_jsonl(chunks_path)
            if tensor.ndim != 2 or tensor.shape[0] != len(cached_chunks):
                raise ValueError(f"Embedding/chunk alignment failed for {doc_id}")
            reused = True
        else:
            encode_started = time.perf_counter()
            if chunks:
                dense = runtime.encode([chunk["text"] for chunk in chunks], batch_size=2,
                                       max_length=CHUNK_SIZE)
                tensor = torch.from_numpy(dense).cpu()
            else:
                # B0 remains text-only: an image-only PDF has no invented OCR/text
                # vectors. 1024 is the pinned BGE-M3 dense embedding dimension.
                tensor = torch.empty((0, 1024), dtype=torch.float32)
            encode_seconds = time.perf_counter() - encode_started
            total_encode_seconds += encode_seconds
            target.mkdir(parents=True, exist_ok=True)
            torch.save(tensor, embeddings_path)
            write_jsonl(chunks_path, chunks)
            metadata = {
                **expected, "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "model_snapshot_path": str(Path(runtime.model_path).resolve()),
                "library_versions": {"FlagEmbedding": version("FlagEmbedding"),
                                     "torch": torch.__version__, "transformers": version("transformers")},
                "embedding_shape": list(tensor.shape), "embedding_dtype": str(tensor.dtype),
                "num_pages": page_metadata["num_pages"], "page_indices": page_metadata["page_indices"],
                "empty_text_pages": page_metadata["empty_text_pages"], "num_chunks": len(chunks),
                "batch_size": 2, "use_fp16_inference": runtime.use_fp16,
                "encode_seconds": encode_seconds,
                "empty_document_policy": "no OCR; all pages receive sentinel score and page_idx tie-break"
                if not chunks else None,
            }
            write_json(metadata_path, metadata)
        total_chunks += len(chunks)
        documents.append({"doc_id": doc_id, "num_pages": len(pages), "num_chunks": len(chunks),
                          "empty_text_pages": len(page_metadata["empty_text_pages"]),
                          "cache_reused": reused, "cache_dir": str(target.resolve())})
        result = {"phase": "offline_text_extract_chunk_embed", "model_load_ms": runtime.load_ms,
                  "total_stage_seconds": time.perf_counter() - stage_started,
                  "total_embedding_seconds": total_encode_seconds, "documents": documents,
                  "number_of_chunks": total_chunks, **cuda_telemetry()}
        write_json(OUTPUTS / "b0_index_telemetry.json", result)
        print(json.dumps({"progress": f"{number}/{len(doc_ids)}", "doc_id": doc_id,
                          "pages": len(pages), "chunks": len(chunks), "cache_reused": reused}))
    print(json.dumps({"documents": len(result["documents"]), "chunks": result["number_of_chunks"],
                      "resource": cuda_telemetry()}, indent=2))


def complete_page_ranking(ranking: list[dict], page_count: int) -> list[dict]:
    """Append pages without extractable text after scored pages deterministically."""
    present = {int(item["page_idx"]) for item in ranking}
    if any(page < 0 or page >= page_count for page in present):
        raise ValueError("BGE ranking contains an out-of-range page")
    complete = [dict(item) for item in ranking]
    for page_idx in range(page_count):
        if page_idx not in present:
            complete.append({"page_idx": page_idx, "page_score": -1.0e9,
                             "best_chunk_idx": None, "best_chunk_score": None,
                             "best_chunk_text": None, "number_of_chunks_on_page": 0,
                             "empty_text_page": True})
    for rank, item in enumerate(complete, 1):
        item["rank"] = rank
    if len(complete) != page_count:
        raise AssertionError("Completed BGE ranking does not cover every PDF page")
    return complete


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
        ranking = complete_page_ranking(aggregate_max_page_scores(scores, chunks), metadata["num_pages"])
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
