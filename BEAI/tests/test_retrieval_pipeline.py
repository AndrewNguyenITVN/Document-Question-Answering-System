from types import SimpleNamespace

import numpy as np

from app.retrieval_pipeline import RetrievalPipeline, hybrid_rrf
from app.schemas import ChunkMetadata


def chunk(index: int, content: str, *, page: int = 1, section: str = "s1") -> ChunkMetadata:
    return ChunkMetadata(
        userId="benchmark:qasper",
        documentId=7,
        documentName="paper.pdf",
        pageNumber=page,
        chunkIndex=index,
        layoutType="paragraph",
        excerpt=content,
        content=content,
        filePath="paper.pdf",
        sectionKey=section,
    )


def test_hybrid_rrf_keeps_dense_only_and_lexical_only_candidates() -> None:
    dense_only = chunk(0, "semantic representation learning")
    lexical_only = chunk(1, "The exact zebra token identifies the answer.")

    ranked = hybrid_rrf(
        "zebra token",
        [(dense_only, 0.91)],
        [dense_only, lexical_only],
        depth=5,
    )

    assert {item.chunkIndex for item, _dense, _score in ranked} == {0, 1}
    assert next(score for item, score, _rank in ranked if item.chunkIndex == 1) == 0.0


def test_pipeline_reports_shared_hybrid_strategy() -> None:
    dense = chunk(0, "dense result")
    lexical = chunk(1, "rareterm answer")

    class Store:
        def search(self, *_args, **_kwargs):
            return [(dense, 0.9)]

        def list_chunks(self, *_args, **_kwargs):
            return [dense, lexical]

    class Reranker:
        def rerank(self, _question, candidates, top_k):
            return [(item, score, score) for item, score in candidates[:top_k]]

    pipeline = RetrievalPipeline(
        SimpleNamespace(retrieval_score_threshold=None, context_chunk_max_chars=500),
        Store(),
        Reranker(),
    )
    outcome = pipeline.retrieve(
        question="rareterm",
        query_embedding=np.zeros(4, dtype="float32"),
        user_id="benchmark:qasper",
        document_ids=[7],
        candidate_k=5,
        final_k=5,
        retrieval_mode="hybrid_rrf",
        context_strategy="page",
    )

    assert outcome.rank_mode == "hybrid_rrf:page"
    assert {item.chunkIndex for item, _dense, _score in outcome.ranked} == {0, 1}
