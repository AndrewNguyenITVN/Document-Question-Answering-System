# DQAS AI Service

FastAPI backend for OCR, chunking, dense RAG retrieval with Qdrant, BGE-M3 embeddings, BGE reranking, and local Ollama answering.

## Stack

- Embedding: `BAAI/bge-m3`
- Vector database: Qdrant dense vectors, cosine distance
- Reranker: `BAAI/bge-reranker-v2-m3`
- LLM: Ollama, configured by `OLLAMA_MODEL`
- Retrieval flow: retrieve 30 dense candidates, rerank in batch, send top 5 chunks to the LLM

The code stores full chunk text and metadata in Qdrant payloads. Hybrid search is not enabled yet because dense BGE-M3 retrieval is the lowest-risk first step, but the Qdrant store is isolated so sparse vectors can be added later without changing the Java API.

The default query profile is balanced for RTX 3060:

```text
RETRIEVAL_TOP_K=15
RERANK_TOP_K=5
RERANKER_MAX_LENGTH=1024
RERANKER_BATCH_SIZE=16
CONTEXT_CHUNK_MAX_CHARS=1100
```

The service logs `RAG_TIMING` for query embedding, Qdrant search, reranking, Ollama generation, and total latency.

## Prerequisites

Qdrant:

```powershell
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage qdrant/qdrant
```

Ollama:

```powershell
ollama run qwen3.5:9b
```

Python dependencies:

```powershell
cd C:\Users\Admin\Documents\LuanVan\Code\BEAI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

For RTX 3060 GPU acceleration with CUDA 12.6, install a CUDA-enabled PyTorch build inside `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu126
```

Verify:

```powershell
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
```

## Run

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Swagger UI:

```text
http://localhost:8000/docs
```

## Endpoints

- `GET /ai/health`
- `GET /ai/debug/index`
- `POST /ai/documents/process`
- `POST /ai/rag/ask`
- `POST /ai/documents/delete-index`
