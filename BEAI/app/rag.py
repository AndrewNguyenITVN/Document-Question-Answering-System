import re

from app.config import Settings
from app.embedding import EmbeddingService
from app.llm import OllamaClient
from app.reranker import RerankerService
from app.schemas import Citation, RagAskRequest, RagAskResponse
from app.vector_store import VectorStore


NO_INFO_EN = "The information was not found in the provided documents."
NO_INFO_VI = "Không tìm thấy thông tin này trong tài liệu đã cung cấp."
NO_INFO_JA = "提供された文書内に該当する情報は見つかりませんでした。"


class RagService:
    def __init__(
        self,
        settings: Settings,
        embeddings: EmbeddingService,
        reranker: RerankerService,
        store: VectorStore,
    ):
        self.settings = settings
        self.embeddings = embeddings
        self.reranker = reranker
        self.store = store
        self.llm = OllamaClient(settings)

    def ask(self, request: RagAskRequest) -> RagAskResponse:
        retrieval_top_k = self.settings.retrieval_top_k
        final_top_k = min(request.topK or self.settings.default_top_k, self.settings.rerank_top_k)
        query = self.embeddings.encode([request.question])[0]
        candidates = self.store.search(
            query,
            str(request.userId or "default"),
            request.documentIds,
            retrieval_top_k,
            self.settings.retrieval_score_threshold,
        )
        if not candidates:
            return RagAskResponse(answer=no_info_message(request.question), sources=[])

        reranked = self.reranker.rerank(request.question, candidates, final_top_k)
        if not reranked:
            return RagAskResponse(answer=no_info_message(request.question), sources=[])

        llm_contexts = [(metadata, rerank_score) for metadata, _dense_score, rerank_score in reranked]
        answer = self.llm.answer(request.question, llm_contexts, request.chatHistory, request.thinking)
        if not answer:
            answer = no_info_message(request.question)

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
            )
            for meta, dense_score, rerank_score in reranked
        ]
        return RagAskResponse(answer=answer, sources=sources)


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
