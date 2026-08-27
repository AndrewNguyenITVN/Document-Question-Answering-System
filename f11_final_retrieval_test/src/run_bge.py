from __future__ import annotations

import argparse
import gc
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(WORKSPACE / "b0_bge_m3_test" / "src"))

import torch

from b0_bge.bge_runtime import BGERuntime, aggregate_max_page_scores, load_document_cache
from b0_bge.io_utils import read_jsonl as upstream_read_jsonl, safe_doc_id
from b0_bge.text_index import chunk_alignment_sha256, chunk_pages, extract_pages
from f11.config import BGE, BLIND_POPULATION, CACHE, OUTPUTS, PDFS
from f11.io_utils import (canonical_sha, question_hash, ranking_hash, read_json,
                          write_json, write_jsonl)


def blind_rows() -> list[dict]:
    payload = read_json(BLIND_POPULATION)
    if payload["phase"] != "A_BLIND_RETRIEVAL_INPUT":
        raise RuntimeError("Not a blind input")
    allowed = {"sample_id", "doc_id", "question"}
    if any(set(row) != allowed for row in payload["rows"]):
        raise RuntimeError("Blind population contains forbidden fields")
    return payload["rows"]


def cuda() -> dict:
    if not torch.cuda.is_available():
        return {"gpu_name": "cpu", "peak_cuda_allocated_mb": 0.0, "peak_cuda_reserved_mb": 0.0}
    return {"gpu_name": torch.cuda.get_device_name(0),
            "peak_cuda_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2}


def index() -> None:
    rows = blind_rows()
    docs = list(dict.fromkeys(row["doc_id"] for row in rows))
    runtime = BGERuntime(BGE["model"], BGE["revision"])
    started = time.perf_counter()
    results, total_chunks, embed_times = [], 0, []
    for number, doc_id in enumerate(docs, 1):
        pdf = (PDFS / doc_id).resolve()
        if pdf.parent != PDFS.resolve() or not pdf.is_file():
            raise FileNotFoundError(pdf)
        doc_started = time.perf_counter()
        pages, page_meta = extract_pages(pdf, doc_id, CACHE, force=False)
        chunks = chunk_pages(pages, runtime.tokenizer, BGE["chunk_size"], BGE["chunk_overlap"])
        target = CACHE / "bge" / safe_doc_id(doc_id)
        embeddings_path = target / "embeddings.pt"
        chunks_path = target / "chunks.jsonl"
        metadata_path = target / "metadata.json"
        expected = {"doc_id": doc_id, "model_name": BGE["model"], "model_revision": BGE["revision"],
                    "chunk_size": BGE["chunk_size"], "chunk_overlap": BGE["chunk_overlap"],
                    "cross_page_chunks": False, "normalized": True,
                    "similarity": BGE["similarity"], "page_aggregation": "max",
                    "chunk_alignment_sha256": chunk_alignment_sha256(chunks)}
        reused, encode_seconds = False, 0.0
        if embeddings_path.exists() and chunks_path.exists() and metadata_path.exists():
            metadata = read_json(metadata_path)
            if any(metadata.get(key) != value for key, value in expected.items()):
                raise RuntimeError(f"Incompatible BGE cache for {doc_id}")
            tensor = torch.load(embeddings_path, map_location="cpu", weights_only=True)
            cached_chunks = upstream_read_jsonl(chunks_path)
            if tensor.shape != (len(cached_chunks), BGE["dimension"]):
                raise RuntimeError(f"BGE cache shape mismatch for {doc_id}")
            reused = True
        else:
            encode_started = time.perf_counter()
            if chunks:
                dense = runtime.encode([chunk["text"] for chunk in chunks], batch_size=BGE["batch_size"],
                                       max_length=BGE["chunk_size"])
                tensor = torch.from_numpy(dense).cpu()
            else:
                tensor = torch.empty((0, BGE["dimension"]), dtype=torch.float32)
            encode_seconds = time.perf_counter() - encode_started
            embed_times.append(encode_seconds)
            target.mkdir(parents=True, exist_ok=True)
            torch.save(tensor, embeddings_path)
            write_jsonl(chunks_path, chunks)
            metadata = {**expected, "created_at_utc": datetime.now(timezone.utc).isoformat(),
                        "model_snapshot_path": str(Path(runtime.model_path).resolve()),
                        "num_pages": page_meta["num_pages"], "page_indices": page_meta["page_indices"],
                        "empty_text_pages": page_meta["empty_text_pages"], "num_chunks": len(chunks),
                        "embedding_shape": list(tensor.shape), "embedding_dtype": str(tensor.dtype),
                        "batch_size": BGE["batch_size"], "use_fp16_inference": runtime.use_fp16,
                        "encode_seconds": encode_seconds,
                        "text_available": bool(chunks)}
            write_json(metadata_path, metadata)
        total_chunks += len(chunks)
        results.append({"doc_id": doc_id, "page_count": len(pages), "chunk_count": len(chunks),
                        "text_available": bool(chunks), "cache_reused": reused,
                        "extract_index_seconds": time.perf_counter() - doc_started,
                        "embedding_seconds": float(metadata.get("encode_seconds", 0.0)),
                        "cache_dir": str(target.resolve())})
        write_json(OUTPUTS / "f11_bge_index_telemetry.json", {"documents": results, "chunk_count": total_chunks,
                   "elapsed_seconds": time.perf_counter() - started, **cuda()})
        if number % 20 == 0 or number == len(docs):
            print(json.dumps({"progress": f"{number}/{len(docs)}", "chunks": total_chunks}))
    availability = {
        "schema_version": 1,
        "definition": "true iff frozen B0 PyMuPDF extraction produced at least one BGE chunk for the document",
        "computed_after_population_freeze": True,
        "population_membership_changed": False,
        "documents": [{"doc_id": row["doc_id"], "text_available": row["text_available"],
                       "chunk_count": row["chunk_count"]} for row in results],
    }
    by_doc = {row["doc_id"]: row["text_available"] for row in results}
    availability["text_bearing_document_count"] = sum(by_doc.values())
    availability["no_text_document_count"] = len(by_doc) - sum(by_doc.values())
    availability["text_bearing_qa_count"] = sum(by_doc[row["doc_id"]] for row in rows)
    availability["no_text_qa_count"] = len(rows) - availability["text_bearing_qa_count"]
    write_json(OUTPUTS / "f11_text_availability.json", availability)


def complete(ranked: list[dict], page_count: int) -> tuple[list[int], list[float]]:
    scores = {int(item["page_idx"]): float(item["page_score"]) for item in ranked}
    ordered = sorted(range(page_count), key=lambda page: (-scores.get(page, -1.0e9), page))
    return ordered, [scores.get(page, -1.0e9) for page in ordered]


def retrieve() -> None:
    rows = blind_rows()
    runtime = BGERuntime(BGE["model"], BGE["revision"])
    expected = {"model_name": BGE["model"], "model_revision": BGE["revision"],
                "chunk_size": BGE["chunk_size"], "chunk_overlap": BGE["chunk_overlap"],
                "cross_page_chunks": False, "normalized": True, "similarity": BGE["similarity"],
                "page_aggregation": "max"}
    caches = {doc_id: load_document_cache(CACHE, doc_id, {**expected, "doc_id": doc_id})
              for doc_id in dict.fromkeys(row["doc_id"] for row in rows)}
    output, latencies = [], []
    config_hash = canonical_sha(BGE)
    for number, sample in enumerate(rows, 1):
        embeddings, chunks, metadata = caches[sample["doc_id"]]
        started = time.perf_counter()
        query = runtime.encode([sample["question"]], batch_size=1, max_length=BGE["chunk_size"])[0]
        if len(chunks):
            chunk_scores = embeddings @ torch.from_numpy(query).float()
            ranked = aggregate_max_page_scores(chunk_scores, chunks)
        else:
            ranked = []
        pages, scores = complete(ranked, int(metadata["num_pages"]))
        elapsed = (time.perf_counter() - started) * 1000
        latencies.append(elapsed)
        output.append({"sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
                       "question_hash": question_hash(sample["question"]), "page_count": len(pages),
                       "ordered_pages": pages, "scores": scores, "model_config_sha256": config_hash,
                       "ranking_sha256": ranking_hash(sample["sample_id"], sample["doc_id"], pages, scores),
                       "query_and_scoring_ms": round(elapsed, 3)})
        if number % 20 == 0 or number == len(rows):
            write_jsonl(OUTPUTS / "f11_bge_full_rankings.jsonl", output)
            print(json.dumps({"progress": f"{number}/{len(rows)}"}))
    write_json(OUTPUTS / "f11_bge_query_telemetry.json", {"queries": len(output),
               "average_query_ms": statistics.fmean(latencies), "max_query_ms": max(latencies), **cuda()})
    del runtime
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("index", "retrieve"))
    {"index": index, "retrieve": retrieve}[parser.parse_args().command]()
