# DQAS AI Service

FastAPI backend for OCR, chunking, dense RAG retrieval with Qdrant, BGE-M3 embeddings, BGE reranking, and local Ollama answering.

## Stack

- Embedding: `BAAI/bge-m3`
- Vector database: Qdrant dense vectors, cosine distance
- Reranker: `BAAI/bge-reranker-v2-m3`
- LLM: Ollama, configured by `OLLAMA_MODEL`
- Translation LLM: TranslateGemma 4B, configured separately by `OLLAMA_TRANSLATION_MODEL`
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

## Exclusive GPU task scheduling

The single-GPU demo runs exactly one heavy task at a time: `translation`, `rag`, `indexing`, or
`evaluation`. A conflicting request receives HTTP 409 with code `GPU_TASK_BUSY`. Inspect the live
owner and model placement with:

```text
GET /ai/gpu/status
```

Inactive SentenceTransformer/CrossEncoder weights stay in system RAM. Indexing moves BGE-M3 to
CUDA; local translation parks BGE and uses `translategemma:4b`; RAG keeps query retrieval on CPU
and gives the GPU to `qwen3.5:9b`. Before Ollama generation, any remaining PyTorch CUDA allocations
and the PaddleOCR GPU worker are released. Run one Uvicorn worker (the default command below),
because the coordinator is process-local.

Recommended RTX 3060 settings:

```text
OLLAMA_MODEL=qwen3.5:9b
OLLAMA_TRANSLATION_MODEL=translategemma:4b
OLLAMA_NUM_CTX=12288
OLLAMA_NUM_PREDICT=4096
OLLAMA_KEEP_ALIVE=10m
RAG_RETRIEVAL_DEVICE=cpu
```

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

PaddleOCR uses `paddlepaddle-gpu==3.2.2` from `requirements.txt`. If an older CPU build is already installed, replace it inside `.venv`:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip uninstall -y paddlepaddle
python -m pip install paddlepaddle-gpu==3.2.2 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
```

Verify:

```powershell
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
.\.venv\Scripts\python.exe -c "import paddle; print(paddle.__version__); print(paddle.is_compiled_with_cuda()); print(paddle.device.get_device())"
```

Device settings default to automatic GPU selection:

```text
AI_DEVICE=auto
OCR_DEVICE=auto
OCR_MIN_TEXT_CHARS=80
```

`OCR_MIN_TEXT_CHARS` skips OCR for PDF pages that already contain enough extractable text, which keeps text-layer PDFs fast while still using OCR for scanned/low-text pages.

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
- `GET /ai/pdf/translation-services`
- `POST /ai/pdf/translate`
- `POST /ai/markdown/translate`

The Markdown translation endpoint accepts UTF-8 `.md` files up to 5 MB. It translates headings,
paragraphs, list items, quotes, footnotes, and individual table cells while preserving YAML front
matter, fenced/indented code, formulas, URLs, link destinations, line endings, and GFM table
delimiters. Provider-sized chunks prevent long lines from being silently truncated.
