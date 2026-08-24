from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from time import perf_counter
from typing import Any

import numpy as np

from app.schemas import ChunkMetadata


RRF_K = 60


@dataclass
class RetrievalOutcome:
    ranked: list[tuple[ChunkMetadata, float, float]]
    dense_candidates: list[tuple[ChunkMetadata, float]]
    search_ms: int
    rerank_ms: int
    rank_mode: str
    corpus_size: int = 0
    query_complexity: str = "fixed"
    effective_candidate_k: int = 0
    effective_final_k: int = 0
    structure_version: str = "flat_v1"
    collapsed_children: int = 0
    removed_duplicates: int = 0
    distinct_sections: int = 0


class RetrievalPipeline:
    """Shared, CPU-friendly retrieval path for production RAG and benchmarks."""

    def __init__(self, settings, store, reranker) -> None:
        self.settings = settings
        self.store = store
        self.reranker = reranker

    def retrieve(
        self,
        *,
        question: str,
        query_embedding: np.ndarray,
        user_id: str,
        document_ids: list[int],
        candidate_k: int,
        final_k: int,
        retrieval_mode: str = "dense",
        context_strategy: str = "page",
    ) -> RetrievalOutcome:
        search_started = perf_counter()
        mode = normalize_retrieval_mode(retrieval_mode)
        dense_depth = max(candidate_k, final_k)
        dense = self.store.search(
            query_embedding,
            user_id,
            document_ids,
            dense_depth,
            self.settings.retrieval_score_threshold,
        )
        corpus: list[ChunkMetadata] = []
        if mode.startswith("hybrid"):
            corpus = self.store.list_chunks(user_id, document_ids)
        if mode.startswith("hybrid"):
            candidates = hybrid_rrf(question, dense, corpus, dense_depth)
        else:
            candidates = [
                (metadata, float(score), float(score))
                for metadata, score in dense
            ]
        search_ms = elapsed_ms(search_started)

        rerank_started = perf_counter()
        if mode in {"dense_rerank", "hybrid_rerank"} and len(candidates) > final_k:
            rerank_input = [
                (metadata, rank_score)
                for metadata, _dense_score, rank_score in candidates
            ]
            reranked = self.reranker.rerank(question, rerank_input, final_k)
            dense_scores = {
                chunk_key(metadata): dense_score
                for metadata, dense_score, _rank_score in candidates
            }
            ranked = [
                (metadata, dense_scores.get(chunk_key(metadata), dense_score), rerank_score)
                for metadata, dense_score, rerank_score in reranked
            ]
            rank_mode = mode
        else:
            ranked = candidates[:final_k]
            rank_mode = "hybrid_rrf" if mode.startswith("hybrid") else "dense"

        return RetrievalOutcome(
            ranked=ranked,
            dense_candidates=dense,
            search_ms=search_ms,
            rerank_ms=elapsed_ms(rerank_started),
            rank_mode=f"{rank_mode}:{context_strategy}",
            corpus_size=len(corpus),
        )


def normalize_retrieval_mode(value: Any) -> str:
    normalized = str(value or "dense").strip().lower()
    if normalized in {"dense", "dense_rerank", "hybrid_rrf", "hybrid_rerank"}:
        return normalized
    return "dense"


def hybrid_rrf(
    question: str,
    dense: list[tuple[ChunkMetadata, float]],
    corpus: list[ChunkMetadata],
    depth: int,
) -> list[tuple[ChunkMetadata, float, float]]:
    if not corpus:
        return [(metadata, float(score), float(score)) for metadata, score in dense]
    lexical_scores = bm25_scores(corpus, retrieval_tokens(question))
    lexical_order = sorted(
        range(len(corpus)),
        key=lambda index: (-lexical_scores[index], corpus[index].documentId, corpus[index].chunkIndex),
    )
    lexical_order = [index for index in lexical_order if lexical_scores[index] > 0][:depth]
    dense_by_key = {chunk_key(metadata): (metadata, float(score)) for metadata, score in dense}
    lexical_by_key = {chunk_key(corpus[index]): corpus[index] for index in lexical_order}
    dense_rank = {chunk_key(metadata): rank for rank, (metadata, _score) in enumerate(dense, start=1)}
    lexical_rank = {chunk_key(corpus[index]): rank for rank, index in enumerate(lexical_order, start=1)}
    keys = set(dense_by_key) | set(lexical_by_key)
    fused: list[tuple[ChunkMetadata, float, float]] = []
    for key in keys:
        if key in dense_by_key:
            metadata, dense_score = dense_by_key[key]
        else:
            metadata, dense_score = lexical_by_key[key], 0.0
        score = 0.0
        if key in dense_rank:
            score += 0.5 / (RRF_K + dense_rank[key])
        if key in lexical_rank:
            score += 0.5 / (RRF_K + lexical_rank[key])
        fused.append((metadata, dense_score, score))
    fused.sort(key=lambda item: (-item[2], -item[1], item[0].documentId, item[0].chunkIndex))
    return fused[:depth]


def bm25_scores(corpus: list[ChunkMetadata], query_tokens: list[str]) -> list[float]:
    if not corpus or not query_tokens:
        return [0.0] * len(corpus)
    documents = [retrieval_tokens(item.content or item.excerpt or "") for item in corpus]
    average_length = sum(len(tokens) for tokens in documents) / max(len(documents), 1)
    document_frequency: Counter[str] = Counter()
    for tokens in documents:
        document_frequency.update(set(tokens))
    scores: list[float] = []
    for tokens in documents:
        counts = Counter(tokens)
        score = 0.0
        for term in set(query_tokens):
            frequency = counts.get(term, 0)
            if not frequency:
                continue
            df = document_frequency.get(term, 0)
            inverse = math.log(1 + (len(documents) - df + 0.5) / (df + 0.5))
            denominator = frequency + 1.5 * (
                1 - 0.75 + 0.75 * len(tokens) / max(average_length, 1)
            )
            score += inverse * frequency * 2.5 / denominator
        scores.append(score)
    return scores


def retrieval_tokens(text: str) -> list[str]:
    stop_words = {
        "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does", "for",
        "from", "has", "have", "how", "in", "is", "it", "of", "on", "or", "that", "the",
        "their", "they", "this", "to", "was", "were", "what", "when", "where", "which", "who",
        "why", "with",
    }
    return [
        token
        for token in re.findall(r"[\w]+", str(text or "").casefold(), flags=re.UNICODE)
        if token not in stop_words
    ]


def chunk_key(metadata: ChunkMetadata) -> tuple[int, int]:
    return int(metadata.documentId), int(metadata.chunkIndex)


def elapsed_ms(started: float) -> int:
    return int((perf_counter() - started) * 1000)
