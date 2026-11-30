from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
from threading import Lock
from time import perf_counter

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

from app.config import get_settings
from app.document_processor import DocumentProcessingCancelled, DocumentProcessor
from app.embedding import get_embedding_service
from app.markdown_translation import router as markdown_translation_router
from app.mmlongbench import MMLongBenchManager
from app.qasper import QasperBenchmarkManager, QasperV2BenchmarkManager
from app.rgb import RGBBenchmarkManager
from app.rag import RagService
from app.visual_rag import VisualRagService
from app.retrieval_eval import run_retrieval_evaluation
from app.pdf_translation import router as pdf_translation_router
from app.reranker import get_reranker_service
from app.schemas import (
    DeleteIndexRequest,
    DeleteIndexResponse,
    HealthResponse,
    ProcessDocumentRequest,
    ProcessDocumentResponse,
    RagAskRequest,
    RagAskResponse,
    RetrievalEvaluationRequest,
    RetrievalEvaluationResponse,
)
from app.task_coordinator import ResourceBusyError, gpu_task_coordinator
from app.vector_store import VectorStore
from app.scifact import SciFactBenchmarkManager


services: dict[str, object] = {}
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
logger = logging.getLogger("dqas-ai")
cancelled_documents: set[int] = set()
cancelled_documents_lock = Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    started = perf_counter()
    settings = get_settings()
    embedding_service = get_embedding_service()
    reranker_service = get_reranker_service()
    services["settings"] = settings
    services["embeddings"] = embedding_service
    services["reranker"] = reranker_service
    services["store"] = VectorStore(settings, embedding_service.dimension)
    services["processor"] = DocumentProcessor(settings)
    gpu_task_coordinator.configure(
        settings,
        embedding_service,
        reranker_service,
        services["processor"].release_gpu,
    )
    services["gpu_tasks"] = gpu_task_coordinator
    rag_class = VisualRagService if settings.rag_engine == "colpali_c3_qwen3" else RagService
    services["rag"] = rag_class(
        settings,
        embedding_service,
        reranker_service,
        services["store"],
        gpu_task_coordinator,
    )
    if isinstance(services["rag"], VisualRagService):
        gpu_task_coordinator.visual_release = services["rag"].worker.close
    services["mmlongbench"] = MMLongBenchManager(
        settings,
        services["processor"],
        embedding_service,
        reranker_service,
        services["store"],
        gpu_task_coordinator,
        services["rag"],
    )
    services["qasper"] = QasperBenchmarkManager(
        settings,
        services["processor"],
        embedding_service,
        reranker_service,
        services["store"],
        gpu_task_coordinator,
        services["rag"],
    )
    services["qasper-v2"] = QasperV2BenchmarkManager(
        settings,
        services["processor"],
        embedding_service,
        reranker_service,
        services["store"],
        gpu_task_coordinator,
        services["rag"],
    )
    scifact_store = VectorStore(
        settings.model_copy(update={"qdrant_collection": "benchmark_beir_scifact"}),
        embedding_service.dimension,
    )
    services["scifact_store"] = scifact_store
    services["scifact"] = SciFactBenchmarkManager(
        settings,
        services["processor"],
        embedding_service,
        reranker_service,
        scifact_store,
        gpu_task_coordinator,
        services["rag"],
    )
    services["rgb"] = RGBBenchmarkManager(
        settings,
        services["processor"],
        embedding_service,
        reranker_service,
        services["store"],
        gpu_task_coordinator,
        services["rag"],
    )
    if settings.warmup_on_startup:
        warmup_started = perf_counter()
        embedding_service.encode(["warmup query"])
        if settings.reranker_enabled:
            reranker_service.warmup()
        logger.info("WARMUP_DONE durationMs=%s", int((perf_counter() - warmup_started) * 1000))
    gpu_task_coordinator.park_torch_models()
    logger.info("AI_STARTUP_DONE durationMs=%s", int((perf_counter() - started) * 1000))
    yield
    if isinstance(services.get("rag"), VisualRagService):
        services["rag"].worker.close()
    services["processor"].release_gpu()


app = FastAPI(
    title="DQAS AI Service",
    version="1.0.0",
    description="OCR, PDF conversion, chunking, BGE embeddings, Qdrant retrieval, reranking, and RAG using local Ollama.",
    lifespan=lifespan,
)
app.include_router(pdf_translation_router)
app.include_router(markdown_translation_router)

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
    if settings.rag_engine == "colpali_c3_qwen3":
        return HealthResponse(status="ok", embeddingModel="vidore/colpali-v1.2",
                              llmProvider="transformers", llmModel="Qwen/Qwen3-VL-8B-Instruct")
    return HealthResponse(
        status="ok",
        embeddingModel=settings.embedding_model,
        llmProvider=settings.llm_provider,
        llmModel=settings.llm_model,
    )


@app.get("/ai/debug/index")
def debug_index():
    store: VectorStore = services["store"]  # type: ignore[assignment]
    return store.debug_stats()


@app.get("/ai/gpu/status")
def gpu_status():
    return gpu_task_coordinator.status()


@app.post("/ai/evaluations/retrieval", response_model=RetrievalEvaluationResponse)
def evaluate_retrieval(request: RetrievalEvaluationRequest) -> RetrievalEvaluationResponse:
    try:
        settings = services["settings"]
        with gpu_task_coordinator.acquire(
            "evaluation",
            label=f"retrieval evaluation ({len(request.questions)} questions)",
            needs_embedding=True,
            needs_reranker=request.retrievalMode.strip().lower() != "dense",
        ):
            return run_retrieval_evaluation(
                request,
                settings,
                services["embeddings"],
                services["reranker"],
                services["store"],
            )
    except ResourceBusyError as exc:
        raise busy_http_exception(exc) from exc
    except Exception as exc:
        logger.exception("Retrieval evaluation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def benchmark_manager(suite: str) -> MMLongBenchManager:
    normalized = suite.strip().lower()
    if normalized not in {"mmlongbench", "qasper", "qasper-v2", "scifact", "rgb"}:
        raise HTTPException(status_code=404, detail=f"Unknown benchmark suite '{suite}'")
    manager = services.get(normalized)
    if not isinstance(manager, MMLongBenchManager):
        raise HTTPException(status_code=503, detail="Benchmark service is not ready")
    return manager


@app.get("/ai/benchmarks/{suite}/status")
def benchmark_status(suite: str):
    return benchmark_manager(suite).status()


@app.post("/ai/benchmarks/{suite}/download", status_code=202)
def benchmark_download(suite: str, payload: dict = Body(default_factory=dict)):
    try:
        return benchmark_manager(suite).start_download(bool(payload.get("force", False)))
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/ai/benchmarks/{suite}/index", status_code=202)
def benchmark_index(suite: str, payload: dict = Body(default_factory=dict)):
    try:
        return benchmark_manager(suite).start_index(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/ai/benchmarks/{suite}/runs", status_code=202)
def benchmark_run(suite: str, payload: dict = Body(default_factory=dict)):
    try:
        return benchmark_manager(suite).start_run(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/ai/benchmarks/{suite}/runs/{run_id}/resume", status_code=202)
def benchmark_resume(suite: str, run_id: str):
    try:
        return benchmark_manager(suite).start_resume(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/ai/benchmarks/{suite}/cancel")
def benchmark_cancel(suite: str):
    return benchmark_manager(suite).cancel()


@app.get("/ai/benchmarks/{suite}/runs")
def benchmark_runs(suite: str):
    return benchmark_manager(suite).list_runs()


@app.get("/ai/benchmarks/{suite}/runs/{run_id}")
def benchmark_run_detail(suite: str, run_id: str):
    try:
        return benchmark_manager(suite).get_run(run_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/ai/benchmarks/{suite}/runs/{run_id}/export")
def benchmark_export(suite: str, run_id: str, format: str = "json"):
    try:
        path = benchmark_manager(suite).export_path(run_id, format)
        media_type = "text/csv" if path.suffix == ".csv" else "application/json"
        return FileResponse(path, media_type=media_type, filename=path.name)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/ai/documents/process", response_model=ProcessDocumentResponse)
def process_document(request: ProcessDocumentRequest) -> ProcessDocumentResponse:
    try:
        settings = services["settings"]
        with gpu_task_coordinator.acquire(
            "indexing",
            label=f"document {request.documentId}",
            needs_embedding=True,
        ):
            logger.info(
                "PROCESS documentId=%s userId=%s filePath=%s fileType=%s contentType=%s pageStart=%s pageEnd=%s chunkIndexOffset=%s",
                request.documentId,
                request.userId,
                request.filePath,
                request.fileType,
                request.contentType,
                request.pageStart,
                request.pageEnd,
                request.chunkIndexOffset,
            )
            processor: DocumentProcessor = services["processor"]  # type: ignore[assignment]
            embeddings = services["embeddings"]  # type: ignore[assignment]
            store: VectorStore = services["store"]  # type: ignore[assignment]

            document_id = int(request.documentId)

            def should_cancel() -> bool:
                with cancelled_documents_lock:
                    return document_id in cancelled_documents

            total_pages = processor.count_pages(Path(request.filePath), request.fileType or request.contentType)
            pages, chunks, metadatas = processor.process(request, should_cancel=should_cancel)
            if isinstance(services["rag"], VisualRagService):
                services["rag"].ensure_page_anchors(request, pages, chunks, metadatas)
            if should_cancel():
                return ProcessDocumentResponse(documentId=request.documentId, status="CANCELLED", chunks=[])
            if chunks:
                rag = services["rag"]
                if isinstance(rag, VisualRagService) and settings.visual_index_on_upload:
                    rag.index_visual(request, metadatas, should_cancel)
                vectors = embeddings.encode([chunk.content for chunk in chunks])
                if should_cancel():
                    return ProcessDocumentResponse(documentId=request.documentId, status="CANCELLED", chunks=[])
                replace_existing = (request.pageStart or 1) <= 1 and (request.chunkIndexOffset or 0) == 0
                store.add_document(vectors, metadatas, replace_existing=replace_existing)
            logger.info("PROCESS_DONE documentId=%s pages=%s chunks=%s vectors=%s",
                         request.documentId, len(pages), len(chunks), store.total_vectors)
            return ProcessDocumentResponse(
                documentId=request.documentId,
                status="READY",
                totalPages=total_pages,
                processedPages=len(pages),
                chunks=chunks,
            )
    except ResourceBusyError as exc:
        raise busy_http_exception(exc) from exc
    except DocumentProcessingCancelled as exc:
        logger.info("PROCESS_CANCELLED documentId=%s error=%s", request.documentId, exc)
        return ProcessDocumentResponse(documentId=request.documentId, status="CANCELLED", chunks=[])
    except Exception as exc:
        logger.exception("PROCESS_FAILED documentId=%s error=%s", request.documentId, exc)
        return ProcessDocumentResponse(documentId=request.documentId, status="FAILED", chunks=[], error=str(exc))


@app.post("/ai/rag/ask", response_model=RagAskResponse)
def ask(payload: dict = Body(...)) -> RagAskResponse:
    try:
        rag: RagService = services["rag"]  # type: ignore[assignment]
        request = normalize_rag_request(payload)
        settings = services["settings"]
        with gpu_task_coordinator.acquire(
            "rag",
            label=f"question for user {request.userId}",
            ollama_model=settings.ollama_model if settings.llm_uses_ollama else None,
            needs_embedding=bool(request.documentIds),
            needs_reranker=bool(request.documentIds) and settings.reranker_enabled,
            uses_ollama=settings.llm_uses_ollama,
        ):
            logger.info("RAG_ASK userId=%s documents=%s topK=%s question=%s",
                        request.userId, request.documentIds, request.topK, request.question)
            return rag.ask(request)
    except ResourceBusyError as exc:
        raise busy_http_exception(exc) from exc
    except Exception as exc:
        logger.exception("RAG_FAILED payload=%s error=%s", payload, exc)
        raise HTTPException(status_code=502, detail=f"RAG failed: {exc}") from exc


@app.post("/ai/rag/ask-stream")
def ask_stream(payload: dict = Body(...)) -> StreamingResponse:
    rag: RagService = services["rag"]  # type: ignore[assignment]
    request = normalize_rag_request(payload)
    settings = services["settings"]
    try:
        lease = gpu_task_coordinator.acquire(
            "rag",
            label=f"streaming question for user {request.userId}",
            ollama_model=settings.ollama_model if settings.llm_uses_ollama else None,
            needs_embedding=bool(request.documentIds),
            needs_reranker=bool(request.documentIds) and settings.reranker_enabled,
            uses_ollama=settings.llm_uses_ollama,
        )
    except ResourceBusyError as exc:
        raise busy_http_exception(exc) from exc

    def generate():
        try:
            logger.info("RAG_ASK_STREAM userId=%s documents=%s topK=%s question=%s",
                        request.userId, request.documentIds, request.topK, request.question)
            for event in rag.ask_stream(request):
                yield json.dumps(event, ensure_ascii=False) + "\n"
        except Exception as exc:
            logger.exception("RAG_STREAM_FAILED payload=%s error=%s", payload, exc)
            yield json.dumps({"type": "error", "error": str(exc)}, ensure_ascii=False) + "\n"
        finally:
            lease.release()

    return StreamingResponse(generate(), media_type="application/x-ndjson")


def busy_http_exception(exc: ResourceBusyError) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={"code": "GPU_TASK_BUSY", "message": str(exc), "active": exc.active},
    )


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

    raw_images = payload.get("images") or []
    if not isinstance(raw_images, list):
        raw_images = []
    images = []
    for item in raw_images[:6]:
        if not isinstance(item, dict):
            continue
        data = str(item.get("data") or "").strip()
        if not data:
            continue
        images.append({
            "name": str(item.get("name") or "image"),
            "contentType": str(item.get("contentType") or item.get("content_type") or "image/png"),
            "data": data,
        })

    return RagAskRequest(
        userId=payload.get("userId") or payload.get("user_id") or "default",
        question=question,
        documentIds=document_ids,
        chatHistory=chat_history,
        topK=as_int(payload.get("topK") or payload.get("top_k")),
        chatSessionId=as_int(payload.get("chatSessionId") or payload.get("chat_session_id")),
        thinking=as_bool(payload.get("thinking", False)),
        images=images,
    )


@app.post("/ai/documents/delete-index", response_model=DeleteIndexResponse)
def delete_index(request: DeleteIndexRequest) -> DeleteIndexResponse:
    store: VectorStore = services["store"]  # type: ignore[assignment]
    user_id = str(request.userId or "default")
    document_ids = list(request.documentIds)
    if request.documentId is not None:
        document_ids.append(request.documentId)
    if request.cancelProcessing:
        with cancelled_documents_lock:
            cancelled_documents.update(int(document_id) for document_id in document_ids if document_id is not None)
    deleted = store.delete_documents(user_id, document_ids)
    rag = services.get("rag")
    if isinstance(rag, VisualRagService):
        rag.delete_visual(user_id, document_ids)
    return DeleteIndexResponse(deleted=deleted, remaining=store.total_vectors)
