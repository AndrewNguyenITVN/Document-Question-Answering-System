import logging
import math
import re
import unicodedata
from collections import Counter
from time import perf_counter

from app.config import Settings
from app.embedding import EmbeddingService
from app.reranker import RerankerService
from app.schemas import (
    ChunkMetadata,
    RetrievalEvaluationCandidate,
    RetrievalEvaluationRequest,
    RetrievalEvaluationResponse,
    RetrievalEvaluationResult,
    RetrievalEvaluationSummary,
)
from app.vector_store import VectorStore

logger = logging.getLogger("dqas-ai")

ANSWER_HIT_THRESHOLD = 0.28
RRF_K = 60


def run_retrieval_evaluation(
    request: RetrievalEvaluationRequest,
    settings: Settings,
    embeddings: EmbeddingService,
    reranker: RerankerService,
    store: VectorStore,
) -> RetrievalEvaluationResponse:
    mode = normalize_mode(request.retrievalMode)
    top_k = clamp(request.topK, 1, 50)
    final_top_k = clamp(request.finalTopK or min(top_k, settings.rerank_top_k), 1, top_k)
    score_threshold = request.scoreThreshold
    if score_threshold is None:
        score_threshold = settings.retrieval_score_threshold

    results: list[RetrievalEvaluationResult] = []

    for item in request.questions:
        total_started = perf_counter()

        embed_started = perf_counter()
        query = embeddings.encode([item.question])[0]
        embed_ms = elapsed_ms(embed_started)

        search_started = perf_counter()
        dense_candidates = retrieve_candidates(
            mode,
            store,
            query,
            item.question,
            str(request.userId or "default"),
            request.documentIds,
            top_k,
            score_threshold,
        )
        search_ms = elapsed_ms(search_started)

        rerank_started = perf_counter()
        ranked = rank_candidates(mode, reranker, item.question, dense_candidates, final_top_k)
        rerank_ms = elapsed_ms(rerank_started)

        candidates = to_candidate_responses(ranked, item.answer)
        hit_pages = unique_pages(candidates)
        page_metrics = page_retrieval_metrics(item.expectedPages, candidates)
        best_overlap = max((candidate.answerOverlap or 0 for candidate in candidates), default=0.0)
        top_candidate = candidates[0] if candidates else None
        total_ms = elapsed_ms(total_started)

        result = RetrievalEvaluationResult(
            id=item.id,
            chapter=item.chapter,
            question=item.question,
            expectedAnswer=item.answer,
            expectedPages=sorted(set(item.expectedPages)),
            retrievalMode=mode,
            topK=top_k,
            hitPages=hit_pages,
            hitAtK=page_metrics["hitAtK"],
            recallAtK=page_metrics["recallAtK"],
            reciprocalRank=page_metrics["reciprocalRank"],
            answerCitation=top_candidate.citation if top_candidate else None,
            topDenseScore=top_candidate.denseScore if top_candidate else None,
            topRerankScore=top_candidate.rerankScore if top_candidate else None,
            bestAnswerOverlap=round(best_overlap, 4),
            answerFoundInTopK=best_overlap >= ANSWER_HIT_THRESHOLD,
            embedLatencyMs=embed_ms,
            searchLatencyMs=search_ms,
            rerankLatencyMs=rerank_ms,
            totalLatencyMs=total_ms,
            candidates=candidates,
        )
        results.append(result)

        logger.info(
            "RETRIEVAL_EVAL id=%s mode=%s topK=%s pages=%s citation=%s dense=%s rerank=%s latencyMs=%s answerHit=%s",
            item.id,
            mode,
            top_k,
            hit_pages,
            result.answerCitation,
            result.topDenseScore,
            result.topRerankScore,
            total_ms,
            result.answerFoundInTopK,
        )

    summary = summarize(results)
    logger.info(
        "RETRIEVAL_EVAL_DONE mode=%s questions=%s hitRate=%.3f avgLatencyMs=%.1f",
        mode,
        summary.totalQuestions,
        summary.answerHitRate,
        summary.avgTotalLatencyMs,
    )

    return RetrievalEvaluationResponse(
        retrievalMode=mode,
        documentIds=request.documentIds,
        topK=top_k,
        finalTopK=final_top_k,
        scoreThreshold=score_threshold,
        summary=summary,
        results=results,
    )


def rank_candidates(
    mode: str,
    reranker: RerankerService,
    question: str,
    candidates: list[tuple[ChunkMetadata, float]],
    final_top_k: int,
) -> list[tuple[ChunkMetadata, float, float | None]]:
    if mode in {"dense", "hybrid"}:
        return [(metadata, dense_score, None) for metadata, dense_score in candidates[:final_top_k]]

    reranked = reranker.rerank(question, candidates, final_top_k)
    return [(metadata, dense_score, rerank_score) for metadata, dense_score, rerank_score in reranked]


def retrieve_candidates(
    mode: str,
    store: VectorStore,
    query_embedding,
    question: str,
    user_id: str,
    document_ids: list[int],
    top_k: int,
    score_threshold: float | None,
) -> list[tuple[ChunkMetadata, float]]:
    dense_limit = top_k if mode == "dense" else max(top_k, top_k * 3)
    dense_candidates = store.search(query_embedding, user_id, document_ids, dense_limit, score_threshold)
    if not mode.startswith("hybrid"):
        return dense_candidates[:top_k]

    lexical_candidates = lexical_search(question, store.iter_chunks(user_id, document_ids), max(top_k * 3, 30))
    return rrf_fuse(dense_candidates, lexical_candidates, top_k)


def lexical_search(
    question: str,
    chunks: list[ChunkMetadata],
    top_k: int,
) -> list[tuple[ChunkMetadata, float]]:
    query_terms = content_terms(question)
    if not query_terms or not chunks:
        return []

    tokenized: list[tuple[ChunkMetadata, list[str]]] = []
    document_frequency: Counter[str] = Counter()
    total_length = 0

    for chunk in chunks:
        terms = list(content_terms(chunk.content or chunk.excerpt or ""))
        if not terms:
            continue
        tokenized.append((chunk, terms))
        document_frequency.update(set(terms))
        total_length += len(terms)

    if not tokenized:
        return []

    total_docs = len(tokenized)
    avg_length = total_length / total_docs
    scored: list[tuple[ChunkMetadata, float]] = []

    for chunk, terms in tokenized:
        counts = Counter(terms)
        score = 0.0
        for term in query_terms:
            frequency = counts.get(term, 0)
            if frequency == 0:
                continue
            idf = math.log(1 + (total_docs - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5))
            denominator = frequency + 1.2 * (1 - 0.75 + 0.75 * len(terms) / avg_length)
            score += idf * (frequency * 2.2) / denominator
        if score > 0:
            scored.append((chunk, float(score)))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def rrf_fuse(
    dense_candidates: list[tuple[ChunkMetadata, float]],
    lexical_candidates: list[tuple[ChunkMetadata, float]],
    top_k: int,
) -> list[tuple[ChunkMetadata, float]]:
    fused_scores: dict[tuple[str, int, int], float] = {}
    metadata_by_key: dict[tuple[str, int, int], ChunkMetadata] = {}

    for ranked_list, weight in ((dense_candidates, 1.0), (lexical_candidates, 0.8)):
        for rank, (metadata, _score) in enumerate(ranked_list, start=1):
            key = candidate_key(metadata)
            metadata_by_key[key] = metadata
            fused_scores[key] = fused_scores.get(key, 0.0) + weight / (RRF_K + rank)

    fused = [
        (metadata_by_key[key], score)
        for key, score in sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)
    ]
    return fused[:top_k]


def candidate_key(metadata: ChunkMetadata) -> tuple[str, int, int]:
    return (metadata.userId, metadata.documentId, metadata.chunkIndex)


def to_candidate_responses(
    candidates: list[tuple[ChunkMetadata, float, float | None]],
    expected_answer: str | None,
) -> list[RetrievalEvaluationCandidate]:
    rows: list[RetrievalEvaluationCandidate] = []
    for index, (metadata, dense_score, rerank_score) in enumerate(candidates, start=1):
        excerpt = (metadata.content or metadata.excerpt or "").strip()
        rows.append(
            RetrievalEvaluationCandidate(
                rank=index,
                documentId=metadata.documentId,
                documentName=metadata.documentName,
                pageNumber=metadata.pageNumber,
                chunkIndex=metadata.chunkIndex,
                denseScore=round(float(dense_score), 6),
                rerankScore=round(float(rerank_score), 6) if rerank_score is not None else None,
                citation=format_citation(metadata),
                excerpt=truncate(excerpt, 420),
                answerOverlap=answer_overlap(expected_answer, excerpt),
            )
        )
    return rows


def summarize(results: list[RetrievalEvaluationResult]) -> RetrievalEvaluationSummary:
    total = len(results)
    hit_count = sum(1 for result in results if result.answerFoundInTopK)
    page_results = [result for result in results if result.expectedPages]
    page_hit_count = sum(1 for result in page_results if result.hitAtK)
    return RetrievalEvaluationSummary(
        totalQuestions=total,
        answerHitCount=hit_count,
        answerHitRate=round(hit_count / total, 4) if total else 0.0,
        pageGroundTruthCount=len(page_results),
        pageHitCount=page_hit_count,
        pageHitRate=round(page_hit_count / len(page_results), 4) if page_results else 0.0,
        meanRecallAtK=average(result.recallAtK or 0 for result in page_results),
        meanReciprocalRank=average(result.reciprocalRank or 0 for result in page_results),
        avgTotalLatencyMs=average(result.totalLatencyMs for result in results),
        avgEmbedLatencyMs=average(result.embedLatencyMs for result in results),
        avgSearchLatencyMs=average(result.searchLatencyMs for result in results),
        avgRerankLatencyMs=average(result.rerankLatencyMs for result in results),
    )


def page_retrieval_metrics(
    expected_pages: list[int],
    candidates: list[RetrievalEvaluationCandidate],
) -> dict[str, bool | float | None]:
    expected = set(expected_pages or [])
    if not expected:
        return {"hitAtK": None, "recallAtK": None, "reciprocalRank": None}

    found: set[int] = set()
    first_hit_rank: int | None = None

    for candidate in candidates:
        page = candidate.pageNumber
        if page is None or page not in expected:
            continue
        found.add(page)
        if first_hit_rank is None:
            first_hit_rank = candidate.rank

    return {
        "hitAtK": bool(found),
        "recallAtK": round(len(found) / len(expected), 4),
        "reciprocalRank": round(1 / first_hit_rank, 4) if first_hit_rank else 0.0,
    }


def answer_overlap(expected_answer: str | None, excerpt: str) -> float | None:
    if not expected_answer:
        return None
    answer_terms = content_terms(expected_answer)
    if not answer_terms:
        return None
    excerpt_terms = content_terms(excerpt)
    if not excerpt_terms:
        return 0.0
    return round(len(answer_terms & excerpt_terms) / len(answer_terms), 4)


def content_terms(value: str) -> set[str]:
    normalized = strip_accents(value.lower())
    tokens = re.findall(r"[a-z0-9][a-z0-9\-]{2,}", normalized)
    stopwords = {
        "cac",
        "cho",
        "con",
        "cua",
        "duoc",
        "gia",
        "gom",
        "hay",
        "khi",
        "la",
        "mot",
        "nguoi",
        "nhieu",
        "nhung",
        "qua",
        "the",
        "trong",
        "tren",
        "tu",
        "va",
        "voi",
    }
    return {token for token in tokens if token not in stopwords}


def strip_accents(value: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", value) if unicodedata.category(char) != "Mn"
    ).replace("đ", "d")


def format_citation(metadata: ChunkMetadata) -> str:
    name = metadata.documentName or f"document {metadata.documentId}"
    page = f", page {metadata.pageNumber}" if metadata.pageNumber is not None else ""
    return f"{name}{page}"


def unique_pages(candidates: list[RetrievalEvaluationCandidate]) -> list[int]:
    pages: list[int] = []
    for candidate in candidates:
        if candidate.pageNumber is not None and candidate.pageNumber not in pages:
            pages.append(candidate.pageNumber)
    return pages


def normalize_mode(mode: str) -> str:
    normalized = (mode or "dense_rerank").strip().lower()
    if normalized in {"dense", "dense_rerank", "hybrid", "hybrid_rerank"}:
        return normalized
    return "dense_rerank"


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, int(value)))


def average(values) -> float:
    items = list(values)
    return round(sum(items) / len(items), 1) if items else 0.0


def elapsed_ms(started: float) -> int:
    return int((perf_counter() - started) * 1000)


def truncate(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    return value[:max_chars].rsplit(" ", 1)[0].strip() + "..."
