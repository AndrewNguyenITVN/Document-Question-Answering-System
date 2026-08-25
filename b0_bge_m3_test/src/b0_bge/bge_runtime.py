from __future__ import annotations

import json
import statistics
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download

from .io_utils import read_jsonl, safe_doc_id, write_json, write_jsonl
from .text_index import chunk_alignment_sha256, chunk_pages, extract_pages


def cuda_telemetry() -> dict:
    if not torch.cuda.is_available():
        return {"device": "cpu", "max_cuda_memory_allocated_mb": 0.0, "max_cuda_memory_reserved_mb": 0.0}
    return {
        "device": torch.cuda.get_device_name(0),
        "max_cuda_memory_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
        "max_cuda_memory_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
    }


class BGERuntime:
    def __init__(self, model_name: str, revision: str, use_fp16: bool = True, local_files_only: bool = True):
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        self.model_path = snapshot_download(repo_id=model_name, revision=revision, local_files_only=local_files_only)
        from FlagEmbedding import BGEM3FlagModel

        devices = ["cuda:0"] if torch.cuda.is_available() else ["cpu"]
        started = time.perf_counter()
        self.model = BGEM3FlagModel(self.model_path, use_fp16=use_fp16 and torch.cuda.is_available(), devices=devices)
        self.load_ms = (time.perf_counter() - started) * 1000
        self.tokenizer = self.model.tokenizer
        self.model_name = model_name
        self.revision = revision
        self.use_fp16 = use_fp16 and torch.cuda.is_available()

    def encode(self, texts: list[str], batch_size: int, max_length: int) -> np.ndarray:
        output = self.model.encode(
            texts,
            batch_size=batch_size,
            max_length=max_length,
            return_dense=True,
            return_sparse=False,
            return_colbert_vecs=False,
        )
        dense = np.asarray(output["dense_vecs"], dtype=np.float32)
        norms = np.linalg.norm(dense, axis=1)
        if not np.allclose(norms, 1.0, atol=2e-3):
            raise AssertionError(f"BGE-M3 dense vectors are not L2-normalized: {norms.min()}..{norms.max()}")
        return dense


def index_documents(
    samples: list,
    dataset_root: Path,
    cache_root: Path,
    model_name: str,
    revision: str,
    chunk_size: int,
    chunk_overlap: int,
    batch_size: int,
    force: bool,
) -> dict:
    runtime = BGERuntime(model_name, revision)
    documents_dir = dataset_root / "documents"
    doc_ids = list(dict.fromkeys(sample.doc_id for sample in samples))
    stage_started = time.perf_counter()
    document_results = []
    total_chunks = 0
    total_encode_seconds = 0.0
    for doc_id in doc_ids:
        pdf_path = (documents_dir / doc_id).resolve()
        if pdf_path.parent != documents_dir.resolve() or not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)
        pages, page_metadata = extract_pages(pdf_path, doc_id, cache_root, force=force)
        chunks = chunk_pages(pages, runtime.tokenizer, chunk_size, chunk_overlap)
        if any(chunk["doc_id"] != doc_id for chunk in chunks):
            raise AssertionError("Closed-document chunk isolation failed")
        target = cache_root / "bge" / safe_doc_id(doc_id)
        embeddings_path = target / "embeddings.pt"
        chunks_path = target / "chunks.jsonl"
        metadata_path = target / "metadata.json"
        expected = {
            "doc_id": doc_id,
            "model_name": model_name,
            "model_revision": revision,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "normalized": True,
            "similarity": "dot_product_of_l2_normalized_dense_vectors",
            "page_aggregation": "max",
            "chunk_alignment_sha256": chunk_alignment_sha256(chunks),
        }
        reused = False
        if embeddings_path.exists() and chunks_path.exists() and metadata_path.exists() and not force:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if any(metadata.get(key) != value for key, value in expected.items()):
                raise ValueError(f"Incompatible BGE cache for {doc_id}; use --force or a new namespace")
            tensor = torch.load(embeddings_path, map_location="cpu", weights_only=True)
            cached_chunks = read_jsonl(chunks_path)
            if tensor.shape[0] != len(cached_chunks) or chunk_alignment_sha256(cached_chunks) != expected["chunk_alignment_sha256"]:
                raise ValueError(f"Embedding/chunk alignment failed for {doc_id}")
            reused = True
        else:
            encode_started = time.perf_counter()
            dense = runtime.encode([chunk["text"] for chunk in chunks], batch_size=batch_size, max_length=chunk_size)
            encode_seconds = time.perf_counter() - encode_started
            total_encode_seconds += encode_seconds
            tensor = torch.from_numpy(dense).cpu()
            target.mkdir(parents=True, exist_ok=True)
            torch.save(tensor, embeddings_path)
            write_jsonl(chunks_path, chunks)
            metadata = {
                **expected,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "model_snapshot_path": str(Path(runtime.model_path).resolve()),
                "library_versions": {
                    "FlagEmbedding": version("FlagEmbedding"),
                    "torch": torch.__version__,
                    "transformers": version("transformers"),
                },
                "embedding_shape": list(tensor.shape),
                "embedding_dtype": str(tensor.dtype),
                "num_pages": page_metadata["num_pages"],
                "page_indices": page_metadata["page_indices"],
                "num_chunks": len(chunks),
                "batch_size": batch_size,
                "use_fp16_inference": runtime.use_fp16,
                "encode_seconds": encode_seconds,
            }
            write_json(metadata_path, metadata)
        total_chunks += len(chunks)
        document_results.append({
            "doc_id": doc_id,
            "num_pages": len(pages),
            "num_chunks": len(chunks),
            "cache_reused": reused,
            "cache_dir": str(target.resolve()),
        })
    stage_seconds = time.perf_counter() - stage_started
    return {
        "phase": "offline_text_extract_chunk_embed",
        "model_load_ms": runtime.load_ms,
        "total_stage_seconds": stage_seconds,
        "total_embedding_seconds": total_encode_seconds,
        "documents": document_results,
        "number_of_chunks": total_chunks,
        "chunks_per_embedding_second": total_chunks / total_encode_seconds if total_encode_seconds else None,
        **cuda_telemetry(),
    }


def load_document_cache(cache_root: Path, doc_id: str, expected: dict) -> tuple[torch.Tensor, list[dict], dict]:
    target = cache_root / "bge" / safe_doc_id(doc_id)
    metadata = json.loads((target / "metadata.json").read_text(encoding="utf-8"))
    for key, value in expected.items():
        if metadata.get(key) != value:
            raise ValueError(f"Cache metadata mismatch for {doc_id}: {key}")
    chunks = read_jsonl(target / "chunks.jsonl")
    embeddings = torch.load(target / "embeddings.pt", map_location="cpu", weights_only=True).float()
    if embeddings.ndim != 2 or embeddings.shape[0] != len(chunks):
        raise ValueError(f"Embedding/chunk length mismatch for {doc_id}")
    if chunk_alignment_sha256(chunks) != metadata["chunk_alignment_sha256"]:
        raise ValueError(f"Chunk alignment hash mismatch for {doc_id}")
    if any(chunk["doc_id"] != doc_id for chunk in chunks):
        raise ValueError(f"Closed-document isolation failed for {doc_id}")
    return embeddings, chunks, metadata


def aggregate_max_page_scores(scores: torch.Tensor, chunks: list[dict]) -> list[dict]:
    if len(scores) != len(chunks):
        raise ValueError("scores/chunks alignment mismatch")
    best_by_page: dict[int, dict] = {}
    counts: dict[int, int] = {}
    for score, chunk in zip(scores.tolist(), chunks):
        page_idx = int(chunk["page_idx"])
        counts[page_idx] = counts.get(page_idx, 0) + 1
        candidate = {
            "page_idx": page_idx,
            "page_score": float(score),
            "best_chunk_idx": int(chunk["chunk_idx"]),
            "best_chunk_score": float(score),
            "best_chunk_text": chunk["text"],
        }
        current = best_by_page.get(page_idx)
        if current is None or candidate["page_score"] > current["page_score"]:
            best_by_page[page_idx] = candidate
    ranked = sorted(best_by_page.values(), key=lambda item: (-item["page_score"], item["page_idx"]))
    for rank, item in enumerate(ranked, 1):
        item["rank"] = rank
        item["number_of_chunks_on_page"] = counts[item["page_idx"]]
    return ranked


def retrieve_samples(
    samples: list,
    cache_root: Path,
    model_name: str,
    revision: str,
    chunk_size: int,
    chunk_overlap: int,
    query_batch_size: int = 1,
) -> tuple[list[dict], dict]:
    runtime = BGERuntime(model_name, revision)
    expected = {
        "model_name": model_name,
        "model_revision": revision,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "normalized": True,
        "similarity": "dot_product_of_l2_normalized_dense_vectors",
        "page_aggregation": "max",
    }
    caches = {
        doc_id: load_document_cache(cache_root, doc_id, {**expected, "doc_id": doc_id})
        for doc_id in dict.fromkeys(sample.doc_id for sample in samples)
    }
    rows = []
    query_times = []
    retrieval_times = []
    for sample in samples:
        embeddings, chunks, _ = caches[sample.doc_id]
        query_started = time.perf_counter()
        query = runtime.encode([sample.question], batch_size=query_batch_size, max_length=chunk_size)[0]
        query_ms = (time.perf_counter() - query_started) * 1000
        scoring_started = time.perf_counter()
        scores = embeddings @ torch.from_numpy(query).float()
        page_ranking = aggregate_max_page_scores(scores, chunks)
        scoring_ms = (time.perf_counter() - scoring_started) * 1000
        total_ms = query_ms + scoring_ms
        query_times.append(query_ms)
        retrieval_times.append(total_ms)
        top_pages = page_ranking[:5]
        rows.append({
            "sample_id": sample.sample_id,
            "doc_id": sample.doc_id,
            "question": sample.question,
            "raw_gold_pages": sample.raw_gold_pages,
            "audited_gold_pages": sample.audited_gold_pages,
            "evidence_sources": sample.evidence_sources,
            "retrieved_pages": [item["page_idx"] for item in top_pages],
            "page_scores": [item["page_score"] for item in top_pages],
            "top_pages": top_pages,
            "query_encoding_ms": round(query_ms, 3),
            "page_scoring_ms": round(scoring_ms, 3),
            "retrieval_ms": round(total_ms, 3),
        })
    telemetry = {
        "phase": "new_process_query_encode_and_exact_closed_document_retrieval",
        "model_load_ms": runtime.load_ms,
        "queries": len(rows),
        "average_query_encoding_ms": statistics.fmean(query_times),
        "average_retrieval_ms": statistics.fmean(retrieval_times),
        "max_retrieval_ms": max(retrieval_times),
        **cuda_telemetry(),
    }
    return rows, telemetry

