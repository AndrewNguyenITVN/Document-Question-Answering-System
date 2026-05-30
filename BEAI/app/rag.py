from app.config import Settings
from app.embedding import EmbeddingService
from app.llm import OllamaClient
from app.schemas import Citation, RagAskRequest, RagAskResponse
from app.vector_store import VectorStore


NO_INFO = "Không tìm thấy thông tin này trong tài liệu đã chọn."


class RagService:
    def __init__(self, settings: Settings, embeddings: EmbeddingService, store: VectorStore):
        self.settings = settings
        self.embeddings = embeddings
        self.store = store
        self.llm = OllamaClient(settings)

    def ask(self, request: RagAskRequest) -> RagAskResponse:
        top_k = request.topK or self.settings.default_top_k
        query = self.embeddings.encode([request.question])[0]
        results = self.store.search(query, str(request.userId or "default"), request.documentIds, top_k)
        if not results:
            return RagAskResponse(answer=NO_INFO, sources=[])

        answer = self.llm.answer(request.question, results, request.chatHistory, request.thinking)
        if not answer:
            answer = NO_INFO

        sources = [
            Citation(
                documentId=meta.documentId,
                chunkId=None,
                documentName=meta.documentName,
                pageNumber=meta.pageNumber,
                chunkIndex=meta.chunkIndex,
                excerpt=meta.excerpt,
                similarityScore=score,
                quote=meta.excerpt,
                score=score,
            )
            for meta, score in results
        ]
        return RagAskResponse(answer=answer, sources=sources)
