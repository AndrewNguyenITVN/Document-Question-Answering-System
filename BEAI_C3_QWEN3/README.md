# DQAS AI Service

FastAPI backend for OCR, chunking, dense RAG retrieval with Qdrant, BGE-M3 embeddings, BGE reranking, and selectable Ollama/Gemini answer generation.

## Stack

- Embedding: `BAAI/bge-m3`
- Vector database: Qdrant dense vectors, cosine distance
- Reranker: `BAAI/bge-reranker-v2-m3`
- Generator: `LLM_PROVIDER=ollama|gemini` (Ollama remains the safe default)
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

## Optional Gemini generator

Gemini changes only answer generation. PDF processing, BGE-M3, Qdrant, reranking and citation
metadata remain local. Never commit or paste an API key into source code; place a newly-created key
only in the untracked `BEAI/.env` file:

```text
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_new_private_key
GEMINI_MODEL=gemini-3.6-flash
```

Restart BEAI after changing the provider and verify `GET /ai/health` reports `gemini` and the
selected model. Gemini 3.6 Flash is called with minimal thinking during benchmark runs. Its
minimal benchmark answer is scored locally after deterministic citation removal, avoiding a
second API request per question. Set `LLM_PROVIDER=ollama` and restart to return to the original
fully-local behavior.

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

## MMLongBench-Doc benchmark

The same admin page now exposes four complementary suites rather than treating one score as a
complete system verdict:

| Suite | Scope | Primary metric | LLM |
|---|---|---|---|
| QASPER text-only | End-to-end scientific long-document QA | Answer-F1 | Selected generator, thinking off |
| BEIR SciFact test | Open-corpus scientific retrieval | nDCG@10 | Not used |
| RGB English | Controlled-context RAG robustness | Four per-track accuracies | Selected generator, thinking off |
| MMLongBench Text/Layout | Long-PDF/layout stress test | ANLS/accuracy | Optional |

SciFact downloads the official BEIR `corpus.jsonl`, `queries.jsonl`, and test qrels and stores one
title-plus-abstract vector per corpus document in the dedicated Qdrant collection
`benchmark_beir_scifact`. It reports nDCG@10, MAP@10, Recall@10, Recall@100, Precision@10, and
MRR@10. It never calls Ollama, so retrieval quality is not confounded by answer wording.

RGB follows the official controlled-context protocol. It deliberately does not run the provided
passages through Qdrant: doing so would alter the configured positive/noise ratio and invalidate
the noise, rejection, integration, and counterfactual tests. RGB reports each track separately;
the macro shown in the UI is explicitly a diagnostic summary, not an official leaderboard metric.
All suites use isolated storage under `storage/benchmarks`, persist JSON/CSV runs, and share the
abortable safe-cancellation mechanism.

The admin benchmark page at `http://localhost:3000/admin/retrieval-eval` controls an end-to-end,
persistent benchmark runner. The Java API proxies every operation under
`/api/admin/benchmarks/mmlongbench/**`, so only authenticated administrators can download data,
index PDFs, run evaluations, inspect results, or export JSON/CSV.

Workflow:

1. Start Qdrant, BEAI, Java BE, and FE. Ollama is additionally required when `LLM_PROVIDER=ollama`.
2. Open the admin benchmark page and click **Download official dataset**. This stores the free
   research dataset under `storage/benchmarks/mmlongbench-doc/dataset`.
3. Click **Index benchmark PDFs**. Benchmark chunks use Qdrant user namespace
   `benchmark:mmlongbench-doc` and do not create rows in the application database.
4. Start with 50 questions, then set `Max QA` to `0` for the full dataset. Select `Dense only` or
   `Dense + reranker`, gold-document or open-corpus retrieval, and an evidence subset.
5. Compare official-style answer accuracy/F1, Page Hit@K/Recall/MRR, citation precision/recall,
   latency, and per-source/per-document/per-format breakdowns. Export the complete run as JSON or
CSV. Ollama uses its concise answer-extraction stage; Gemini's already-constrained answer is
cleaned locally to avoid a second remote request. Runs survive service restarts in
`storage/benchmarks/mmlongbench-doc/runs`.

End-to-end runs use two resource phases. Phase 1 completes BGE-M3 retrieval and optional BGE
reranking for every selected QA on `RAG_RETRIEVAL_DEVICE` (CPU in the recommended low-VRAM
profile). Phase 2 confirms BGE is parked on CPU and lets Ollama own the GPU for generation and
extraction. Benchmark cancellation is checked between retrieval stages and between streamed
Ollama tokens. Benchmark-only Ollama calls also expose an abort handle before response headers
arrive, allowing **Cancel safely** to shut down that request's socket without stopping Ollama or
touching chatbot requests. It therefore no longer waits for a complete answer/extraction cycle.

MMLongBench-Doc uses 1-based evidence page numbers, matching the PDF page metadata produced here.
`Text/layout` is the fairest current subset for this text/OCR pipeline. `Chart/figure` remains in
the full benchmark deliberately: its lower score measures the missing page-image/visual-retrieval
capability rather than a runner error. `generateAnswers=false` skips Ollama and reports retrieval
metrics only. The dataset is licensed CC BY-NC 4.0 for research/non-commercial use; review the
official repository terms before redistributing it.

The downloader reads all 1,091 QA rows from the official Hugging Face dataset API and downloads
the PDFs from its pinned dataset revision. One upstream PDF currently has inconsistent Xet/LFS
size metadata; on this specific consistency failure the runner removes only the temporary
`.incomplete` file and retrieves missing PDFs from the pinned official GitHub repository. It then
requires all 135 referenced PDFs and validates that every PDF can be opened before reporting
`Ready`.

`RERANKER_ENABLED` controls the normal chatbot path. Benchmark mode is explicit: selecting
`Dense + reranker` runs the configured BGE reranker even when normal RAG has
`RERANKER_ENABLED=false`, while `Dense only` provides the matching ablation baseline.

AI endpoints used by the Java proxy:

- `GET /ai/benchmarks/mmlongbench/status`
- `POST /ai/benchmarks/mmlongbench/download`
- `POST /ai/benchmarks/mmlongbench/index`
- `POST /ai/benchmarks/mmlongbench/runs`
- `POST /ai/benchmarks/mmlongbench/cancel`
- `GET /ai/benchmarks/mmlongbench/runs/{runId}`
- `GET /ai/benchmarks/mmlongbench/runs/{runId}/export?format=json|csv`

The Markdown translation endpoint accepts UTF-8 `.md` files up to 5 MB. It translates headings,
paragraphs, list items, quotes, footnotes, and individual table cells while preserving YAML front
matter, fenced/indented code, formulas, URLs, link destinations, line endings, and GFM table
delimiters. Provider-sized chunks prevent long lines from being silently truncated.
