from contextlib import asynccontextmanager
import logging

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.document_processor import DocumentProcessor
from app.embedding import get_embedding_service
from app.rag import RagService
from app.schemas import (
    DeleteIndexRequest,
    DeleteIndexResponse,
    HealthResponse,
    ProcessDocumentRequest,
    ProcessDocumentResponse,
    RagAskRequest,
    RagAskResponse,
)
from app.vector_store import VectorStore


services: dict[str, object] = {}
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
logger = logging.getLogger("dqas-ai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    embedding_service = get_embedding_service()
    services["settings"] = settings
    services["embeddings"] = embedding_service
    services["store"] = VectorStore(settings.index_dir, embedding_service.dimension)
    services["processor"] = DocumentProcessor(settings.ocr_lang)
    services["rag"] = RagService(settings, embedding_service, services["store"])
    yield


app = FastAPI(
    title="DQAS AI Service",
    version="1.0.0",
    description="OCR, PDF conversion, chunking, embeddings, FAISS indexing, and RAG using local Ollama.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/ai/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        embeddingModel=settings.embedding_model,
        llmProvider="ollama",
        llmModel=settings.ollama_model,
    )


@app.get("/ai/debug/index")
def debug_index():
    store: VectorStore = services["store"]  # type: ignore[assignment]
    by_user: dict[str, int] = {}
    by_document: dict[str, int] = {}
    for item in store.metadata:
        user_id = str(item.get("userId"))
        document_id = str(item.get("documentId"))
        by_user[user_id] = by_user.get(user_id, 0) + 1
        by_document[document_id] = by_document.get(document_id, 0) + 1
    return {
        "vectors": store.index.ntotal,
        "metadata": len(store.metadata),
        "byUser": by_user,
        "byDocument": by_document,
        "metadataPath": str(store.metadata_path),
        "indexPath": str(store.index_path),
    }


@app.post("/ai/documents/process", response_model=ProcessDocumentResponse)
def process_document(request: ProcessDocumentRequest) -> ProcessDocumentResponse:
    try:
        logger.info("PROCESS documentId=%s userId=%s filePath=%s fileType=%s contentType=%s",
                    request.documentId, request.userId, request.filePath, request.fileType, request.contentType)
        processor: DocumentProcessor = services["processor"]  # type: ignore[assignment]
        embeddings = services["embeddings"]  # type: ignore[assignment]
        store: VectorStore = services["store"]  # type: ignore[assignment]

        pages, chunks, metadatas = processor.process(request)
        if chunks:
            vectors = embeddings.encode([chunk.content for chunk in chunks])
            store.add_document(vectors, metadatas)
        logger.info("PROCESS_DONE documentId=%s pages=%s chunks=%s vectors=%s",
                    request.documentId, len(pages), len(chunks), store.index.ntotal)
        return ProcessDocumentResponse(documentId=request.documentId, status="READY", totalPages=len(pages), chunks=chunks)
    except Exception as exc:
        logger.exception("PROCESS_FAILED documentId=%s error=%s", request.documentId, exc)
        return ProcessDocumentResponse(documentId=request.documentId, status="FAILED", chunks=[], error=str(exc))


@app.post("/ai/rag/ask", response_model=RagAskResponse)
def ask(payload: dict = Body(...)) -> RagAskResponse:
    try:
        rag: RagService = services["rag"]  # type: ignore[assignment]
        request = normalize_rag_request(payload)
        logger.info("RAG_ASK userId=%s documents=%s topK=%s question=%s",
                    request.userId, request.documentIds, request.topK, request.question)
        return rag.ask(request)
    except Exception as exc:
        logger.exception("RAG_FAILED payload=%s error=%s", payload, exc)
        raise HTTPException(status_code=502, detail=f"RAG failed: {exc}") from exc


def normalize_rag_request(payload: dict) -> RagAskRequest:
    def as_int(value):
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def as_bool(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on", "deep"}
        return bool(value)

    raw_document_ids = payload.get("documentIds") or payload.get("document_ids") or []
    if not isinstance(raw_document_ids, list):
        raw_document_ids = [raw_document_ids]
    document_ids = [item for item in (as_int(v) for v in raw_document_ids) if item is not None]

    raw_history = payload.get("chatHistory") or payload.get("chat_history") or []
    if not isinstance(raw_history, list):
        raw_history = []
    chat_history = []
    for item in raw_history[-6:]:
        if isinstance(item, dict):
            role = str(item.get("role") or "user")
            content = str(item.get("content") or "")
            if content:
                chat_history.append({"role": role, "content": content})

    question = str(payload.get("question") or "").strip()
    if not question:
        question = " "

    return RagAskRequest(
        userId=payload.get("userId") or payload.get("user_id") or "default",
        question=question,
        documentIds=document_ids,
        chatHistory=chat_history,
        topK=as_int(payload.get("topK") or payload.get("top_k")),
        chatSessionId=as_int(payload.get("chatSessionId") or payload.get("chat_session_id")),
        thinking=as_bool(payload.get("thinking", False)),
    )


@app.post("/ai/documents/delete-index", response_model=DeleteIndexResponse)
def delete_index(request: DeleteIndexRequest) -> DeleteIndexResponse:
    store: VectorStore = services["store"]  # type: ignore[assignment]
    user_id = str(request.userId or "default")
    document_ids = list(request.documentIds)
    if request.documentId is not None:
        document_ids.append(request.documentId)
    deleted = store.delete_documents(user_id, document_ids)
    return DeleteIndexResponse(deleted=deleted, remaining=store.index.ntotal)
