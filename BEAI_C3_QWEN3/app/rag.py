import logging
import re
from time import perf_counter

from app.config import Settings
from app.context_selector import select_structured_contexts
from app.embedding import EmbeddingService
from app.llm import OllamaStreamCompletion, create_llm_client, reader_context_text
from app.query_router import route_query
from app.reranker import RerankerService
from app.retrieval_pipeline import RetrievalOutcome, RetrievalPipeline
from app.schemas import Citation, RagAskRequest, RagAskResponse
from app.task_coordinator import GpuTaskCoordinator
from app.vector_store import VectorStore

logger = logging.getLogger("dqas-ai")

SUMMARY_TERMS = (
    "tom tat",
    "summary",
    "summarize",
    "summarise",
    "summarization",
    "overview",
    "khai quat",
    "tong quan",
)

NO_INFO_EN = "The information was not found in the provided documents."
NO_INFO_VI = "Không tìm thấy thông tin này trong tài liệu đã cung cấp."
NO_INFO_JA = "提供された文書内に該当する情報は見つかりませんでした。"


OUTPUT_LENGTH_WARNING = (
    "Câu trả lời đã chạm giới hạn độ dài. "
    'Bạn có thể yêu cầu "tiếp tục" để nhận phần còn lại.'
)


class RagService:
    def __init__(
        self,
        settings: Settings,
        embeddings: EmbeddingService,
        reranker: RerankerService,
        store: VectorStore,
        task_coordinator: GpuTaskCoordinator,
    ):
        self.settings = settings
        self.embeddings = embeddings
        self.reranker = reranker
        self.store = store
        self.llm = create_llm_client(settings)
        self.task_coordinator = task_coordinator
        self.retrieval_pipeline = RetrievalPipeline(settings, store, reranker)

    def retrieve_evidence(
        self,
        *,
        question: str,
        query_embedding,
        user_id: str,
        document_ids: list[int],
        candidate_k: int,
        final_k: int,
        retrieval_mode: str | None = None,
        context_strategy: str | None = None,
        adaptive_routing: bool | None = None,
    ) -> RetrievalOutcome:
        """One retrieval implementation shared by chatbot and benchmarks."""
        if retrieval_mode is None:
            if self.settings.hybrid_retrieval_enabled:
                retrieval_mode = "hybrid_rerank" if self.settings.reranker_enabled else "hybrid_rrf"
            else:
                retrieval_mode = "dense_rerank" if self.settings.reranker_enabled else "dense"
        if context_strategy is None:
            context_strategy = "structured"
        use_router = self.settings.adaptive_query_routing_enabled if adaptive_routing is None else adaptive_routing
        plan = route_query(question, candidate_k, final_k) if use_router else None
        if plan:
            candidate_k, final_k = plan.candidate_k, plan.final_k
        pipeline_final_k = candidate_k if context_strategy == "structured" else final_k
        outcome = self.retrieval_pipeline.retrieve(
            question=question,
            query_embedding=query_embedding,
            user_id=user_id,
            document_ids=document_ids,
            candidate_k=candidate_k,
            final_k=pipeline_final_k,
            retrieval_mode=retrieval_mode,
            context_strategy=context_strategy,
        )
        outcome.query_complexity = plan.complexity if plan else "fixed"
        outcome.effective_candidate_k = candidate_k
        if context_strategy == "structured":
            selection = select_structured_contexts(
                outcome.ranked,
                final_k,
                intent=plan.intent if plan else "direct",
            )
            outcome.ranked = selection.ranked
            outcome.rank_mode = f"{outcome.rank_mode}:parent_dedup"
            outcome.structure_version = "text_structure_v2"
            outcome.collapsed_children = selection.collapsed_children
            outcome.removed_duplicates = selection.removed_duplicates
            outcome.distinct_sections = selection.distinct_sections
        outcome.effective_final_k = len(outcome.ranked)
        return outcome

    def ask(self, request: RagAskRequest) -> RagAskResponse:
        total_started = perf_counter()
        retrieval_top_k = self.settings.retrieval_top_k
        final_top_k = resolve_final_top_k(request.question, request.topK, self.settings)

        if not request.documentIds:
            self._prepare_llm()
            answer = self.llm.chat(request.question, request.chatHistory, request.images, request.thinking)
            return RagAskResponse(answer=answer, sources=[])

        embed_started = perf_counter()
        query = self.embeddings.encode([request.question])[0]
        embed_ms = elapsed_ms(embed_started)

        outcome = self.retrieve_evidence(
            question=request.question,
            query_embedding=query,
            user_id=str(request.userId or "default"),
            document_ids=request.documentIds,
            candidate_k=retrieval_top_k,
            final_k=final_top_k,
        )
        candidates = outcome.dense_candidates
        search_ms = outcome.search_ms
        if not outcome.ranked:
            if request.images:
                self._prepare_llm()
                answer = self.llm.chat(request.question, request.chatHistory, request.images, request.thinking)
                return RagAskResponse(answer=answer, sources=[])
            logger.info(
                "RAG_TIMING candidates=0 embedMs=%s searchMs=%s totalMs=%s",
                embed_ms,
                search_ms,
                elapsed_ms(total_started),
            )
            return RagAskResponse(answer=no_info_message(request.question), sources=[])

        reranked = outcome.ranked
        rerank_mode = outcome.rank_mode
        rerank_ms = outcome.rerank_ms

        llm_contexts = [(metadata, rerank_score) for metadata, _dense_score, rerank_score in reranked]
        self._prepare_llm()
        llm_started = perf_counter()
        answer = self.llm.answer(request.question, llm_contexts, request.chatHistory, request.thinking, request.images)
        llm_ms = elapsed_ms(llm_started)
        if not answer:
            answer = no_info_message(request.question)

        logger.info(
            "RAG_TIMING candidates=%s final=%s rankMode=%s embedMs=%s searchMs=%s rerankMs=%s llmMs=%s totalMs=%s",
            len(candidates),
            len(reranked),
            rerank_mode,
            embed_ms,
            search_ms,
            rerank_ms,
            llm_ms,
            elapsed_ms(total_started),
        )

        sources = [
            Citation(
                documentId=meta.documentId,
                chunkId=None,
                documentName=meta.documentName,
                pageNumber=meta.pageNumber,
                chunkIndex=meta.chunkIndex,
                excerpt=meta.excerpt,
                similarityScore=dense_score,
                quote=meta.excerpt,
                score=rerank_score,
                context=reader_context_text(meta, self.settings.context_chunk_max_chars),
            )
            for meta, dense_score, rerank_score in reranked
        ]
        return RagAskResponse(answer=answer, sources=sources)

    def ask_stream(self, request: RagAskRequest):
        total_started = perf_counter()
        retrieval_top_k = self.settings.retrieval_top_k
        final_top_k = resolve_final_top_k(request.question, request.topK, self.settings)

        if not request.documentIds:
            yield {"type": "status", "status": "generating", "message": "Generating answer"}
            self._prepare_llm()
            answer_parts: list[str] = []
            completion = OllamaStreamCompletion()
            for token in self.llm.chat_stream(
                request.question,
                request.chatHistory,
                request.images,
                request.thinking,
                completion=completion,
            ):
                answer_parts.append(token)
                yield {"type": "token", "text": token}
            if completion.done_reason == "length":
                yield {"type": "warning", "code": "output_length", "message": OUTPUT_LENGTH_WARNING}
            if not "".join(answer_parts).strip():
                yield {"type": "token", "text": no_info_message(request.question)}
            yield {"type": "sources", "sources": []}
            yield {"type": "done"}
            return

        yield {"type": "status", "status": "embedding", "message": "Encoding question"}
        embed_started = perf_counter()
        query = self.embeddings.encode([request.question])[0]
        embed_ms = elapsed_ms(embed_started)

        yield {"type": "status", "status": "searching", "message": "Searching relevant chunks"}
        outcome = self.retrieve_evidence(
            question=request.question,
            query_embedding=query,
            user_id=str(request.userId or "default"),
            document_ids=request.documentIds,
            candidate_k=retrieval_top_k,
            final_k=final_top_k,
        )
        candidates = outcome.dense_candidates
        search_ms = outcome.search_ms
        if not outcome.ranked:
            if request.images:
                yield {"type": "status", "status": "generating", "message": "Generating answer"}
                self._prepare_llm()
                answer_parts: list[str] = []
                completion = OllamaStreamCompletion()
                for token in self.llm.chat_stream(
                    request.question,
                    request.chatHistory,
                    request.images,
                    request.thinking,
                    completion=completion,
                ):
                    answer_parts.append(token)
                    yield {"type": "token", "text": token}
                if completion.done_reason == "length":
                    yield {"type": "warning", "code": "output_length", "message": OUTPUT_LENGTH_WARNING}
                if not "".join(answer_parts).strip():
                    yield {"type": "token", "text": no_info_message(request.question)}
                yield {"type": "sources", "sources": []}
                yield {"type": "done"}
                return
            answer = no_info_message(request.question)
            yield {"type": "status", "status": "generating", "message": "Preparing answer"}
            yield {"type": "token", "text": answer}
            yield {"type": "sources", "sources": []}
            yield {"type": "done"}
            logger.info(
                "RAG_TIMING_STREAM candidates=0 embedMs=%s searchMs=%s totalMs=%s",
                embed_ms,
                search_ms,
                elapsed_ms(total_started),
            )
            return

        yield {"type": "status", "status": "reranking", "message": "Ranking and selecting evidence"}
        reranked = outcome.ranked
        rerank_mode = outcome.rank_mode
        rerank_ms = outcome.rerank_ms

        sources = [
            Citation(
                documentId=meta.documentId,
                chunkId=None,
                documentName=meta.documentName,
                pageNumber=meta.pageNumber,
                chunkIndex=meta.chunkIndex,
                excerpt=meta.excerpt,
                similarityScore=dense_score,
                quote=meta.excerpt,
                score=rerank_score,
                context=reader_context_text(meta, self.settings.context_chunk_max_chars),
            ).model_dump()
            for meta, dense_score, rerank_score in reranked
        ]
        yield {"type": "sources", "sources": sources}

        llm_contexts = [(metadata, rerank_score) for metadata, _dense_score, rerank_score in reranked]
        yield {"type": "status", "status": "generating", "message": "Generating answer"}
        self._prepare_llm()
        llm_started = perf_counter()
        answer_parts: list[str] = []
        completion = OllamaStreamCompletion()
        for token in self.llm.answer_stream(
            request.question,
            llm_contexts,
            request.chatHistory,
            request.thinking,
            request.images,
            completion=completion,
        ):
            answer_parts.append(token)
            yield {"type": "token", "text": token}
        if completion.done_reason == "length":
            yield {"type": "warning", "code": "output_length", "message": OUTPUT_LENGTH_WARNING}
        llm_ms = elapsed_ms(llm_started)
        if not "".join(answer_parts).strip():
            fallback = no_info_message(request.question)
            yield {"type": "token", "text": fallback}

        logger.info(
            "RAG_TIMING_STREAM candidates=%s final=%s rankMode=%s embedMs=%s searchMs=%s rerankMs=%s llmMs=%s totalMs=%s",
            len(candidates),
            len(reranked),
            rerank_mode,
            embed_ms,
            search_ms,
            rerank_ms,
            llm_ms,
            elapsed_ms(total_started),
        )
        yield {"type": "done"}

    def _prepare_llm(self) -> None:
        if self.settings.llm_uses_ollama:
            self.task_coordinator.prepare_ollama_phase(self.settings.ollama_model)
        else:
            self.task_coordinator.set_phase("remote_generation")

    def _rank_candidates(
        self,
        question: str,
        candidates: list[tuple],
        final_top_k: int,
    ):
        if not self.settings.reranker_enabled:
            return dense_top_k(candidates, final_top_k), "dense_disabled"
        if len(candidates) <= final_top_k:
            return dense_top_k(candidates, final_top_k), "dense_small_set"
        if should_skip_reranker(candidates, self.settings.reranker_skip_score, self.settings.reranker_skip_margin):
            return dense_top_k(candidates, final_top_k), "dense_high_confidence"
        return self.reranker.rerank(question, candidates, final_top_k), "reranker"


def dense_top_k(candidates: list[tuple], top_k: int):
    ranked = sorted(candidates, key=lambda item: item[1], reverse=True)[:top_k]
    return [(metadata, dense_score, dense_score) for metadata, dense_score in ranked]


def should_skip_reranker(candidates: list[tuple], min_score: float, min_margin: float) -> bool:
    if len(candidates) < 2:
        return True
    sorted_scores = sorted((float(score) for _metadata, score in candidates), reverse=True)
    return sorted_scores[0] >= min_score and sorted_scores[0] - sorted_scores[1] >= min_margin


def elapsed_ms(started: float) -> int:
    return int((perf_counter() - started) * 1000)


def resolve_final_top_k(question: str, requested_top_k: int | None, settings: Settings) -> int:
    if is_summary_request(question):
        top_k = requested_top_k or max(settings.default_top_k, settings.rerank_top_k, 12)
        return min(top_k, settings.retrieval_top_k)
    return min(requested_top_k or settings.default_top_k, settings.rerank_top_k)


def is_summary_request(question: str) -> bool:
    normalized = (question or "").lower()
    ascii_normalized = strip_vietnamese_accents(normalized)
    return any(term in normalized or term in ascii_normalized for term in SUMMARY_TERMS)


def strip_vietnamese_accents(value: str) -> str:
    replacements = {
        "à": "a", "á": "a", "ả": "a", "ã": "a", "ạ": "a",
        "ă": "a", "ằ": "a", "ắ": "a", "ẳ": "a", "ẵ": "a", "ặ": "a",
        "â": "a", "ầ": "a", "ấ": "a", "ẩ": "a", "ẫ": "a", "ậ": "a",
        "è": "e", "é": "e", "ẻ": "e", "ẽ": "e", "ẹ": "e",
        "ê": "e", "ề": "e", "ế": "e", "ể": "e", "ễ": "e", "ệ": "e",
        "ì": "i", "í": "i", "ỉ": "i", "ĩ": "i", "ị": "i",
        "ò": "o", "ó": "o", "ỏ": "o", "õ": "o", "ọ": "o",
        "ô": "o", "ồ": "o", "ố": "o", "ổ": "o", "ỗ": "o", "ộ": "o",
        "ơ": "o", "ờ": "o", "ớ": "o", "ở": "o", "ỡ": "o", "ợ": "o",
        "ù": "u", "ú": "u", "ủ": "u", "ũ": "u", "ụ": "u",
        "ư": "u", "ừ": "u", "ứ": "u", "ử": "u", "ữ": "u", "ự": "u",
        "ỳ": "y", "ý": "y", "ỷ": "y", "ỹ": "y", "ỵ": "y",
        "đ": "d",
    }
    return "".join(replacements.get(char, char) for char in value)


def no_info_message(question: str) -> str:
    if re.search(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]", question):
        return NO_INFO_JA
    if re.search(r"[ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", question, re.IGNORECASE):
        return NO_INFO_VI
    vietnamese_terms = {"la", "là", "của", "cho", "với", "trong", "không", "bao", "nào", "gì"}
    tokens = {token.lower() for token in re.findall(r"\w+", question)}
    if tokens & vietnamese_terms:
        return NO_INFO_VI
    return NO_INFO_EN
