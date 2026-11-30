# BEAI C3 + Qwen3-VL deployment

This directory is an API-compatible replacement for `BEAI`. It preserves document processing,
translation, GPU coordination, benchmark administration, request/response schemas, citations and
NDJSON streaming. The chatbot has two runtime modes:

```text
Upload -> OCR/chunking -> BGE-M3 embeddings on CUDA -> Qdrant

Fast -> BGE-M3 retrieval/reranking -> qwen3.5:9b through Ollama on CUDA

Deep -> lazy 144 DPI page rendering -> ColPali v1.2 MaxSim -> top 3 pages
     -> Qwen3-VL-8B-Instruct NF4 on CUDA -> answer + Java-compatible citations
```

Fast is the default path used when the Java request sends `thinking=false`. It follows the stable
chatbot configuration from the original `BEAI`, supports normal conversation history and keeps the
large response limit configured by Ollama. Deep is selected by `thinking=true`; its visual index is
built only on first use so ordinary uploads do not wait for ColPali.

The configuration reproduces the accepted research result:

- ColPali backbone `vidore/colpaligemma-3b-pt-448-base`, revision
  `30ab955d073de4a91dc5a288e8c97226647e3e5a`
- ColPali adapter `vidore/colpali-v1.2`, revision
  `6e6cf48566f6fbb8eb429a4bf90f39006d703317`
- Reader `Qwen/Qwen3-VL-8B-Instruct`, revision
  `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`
- NF4 double quantization, BF16 compute, SDPA, one call, top 3 pages, up to 1024 output tokens
- Reader pixels: 200704 minimum and 401408 maximum

## Start

Qdrant must be reachable at the URL configured in `.env`. Start this service with one worker:

```powershell
cd D:\BEAI_C3_QWEN3
.\start.ps1
```

Java continues to use `AI_SERVICE_BASE_URL=http://localhost:8000`; FE continues to use Java at
port 8080 and the AI service at port 8000. Existing text indexes, benchmark files and translation
downloads are reused. Visual page embeddings are isolated below `D:\BEAI_C3_QWEN3\storage` and
are generated lazily when Deep mode is used for a PDF.

`start.ps1` sets the production chatbot defaults: automatic CUDA selection, local Hugging Face
models, no visual indexing during upload, Fast text RAG, 1024 Deep output tokens, 12 history
messages and 1600 characters per retrieved text chunk. On the 12 GiB RTX 3060, switching between
Fast and Deep can reload the active generation model because both large models cannot remain in
VRAM together. Repeated requests in the same mode use the warm model.

The Qwen3-VL and ColPali snapshots used by Deep are copied to the NVMe hot cache at
`C:\Users\Admin\Documents\LuanVan\Code\.local-models`. The complete Hugging Face cache remains on
drive D. This prevents each Fast-to-Deep switch from reading roughly 22 GiB of model shards from
the external USB disk. Reranking is disabled for the Fast production profile, matching the original
BEAI `.env`; the disabled service does not allocate CrossEncoder weights.

The deployment runs from three virtual environments created inside this directory. To avoid
duplicating about 18 GiB of CUDA packages, each environment has its own interpreter and points to
one already validated, frozen package set on this machine:

- API: `.venv_api`
- ColPali: `.venv_retriever`
- Qwen3-VL: `.venv_reader`

They remain separate because the accepted model versions require incompatible Transformers
versions (4.49.0 and 4.57.6). The API/OCR/translation process uses the existing `BEAI\.venv`.

## Verification completed

- Exact OpenAPI equality with the original BEAI: 23 operations
- Python: 109 tests plus 4 subtests passed
- Java: clean `test bootJar --rerun-tasks` passed
- FE: TypeScript `tsc --noEmit` passed
- Real RTX 3060 smoke: correct answer `7319`, top page 1, warm generation 1.97 s,
  peak CUDA allocation about 6.83 GiB
- Real isolated HTTP flow passed through FE/Java/AI/Qdrant, including upload, indexing,
  regular answer, incremental NDJSON stream, persisted citations, cross-user isolation,
  translation/benchmark proxies, deletion and orphan-vector check
- Production-style 8-page upload: 58.931 s before, 7.814 s after (about 7.5x faster)
- Fast warm answer: 7.126 s total, 5.585 s to first token; a 499-word answer completed without
  the former length-limit warning
- Deep: 105.590 s on the first uncached request, then 6.418 s warm; the response exceeded the old
  64-token benchmark cap without truncation
- After moving only the active Deep snapshots to NVMe: Fast-to-Deep cold 30.638 s, consecutive Deep
  7.993 s. During the cold switch, drive D averaged 0.03 MB/s and peaked at 0.52 MB/s.

Detailed machine-readable evidence is in `validation/integration-http.json` and
`validation/gpu-smoke.json`. The HTTP validation used database
`dqas_c3_validation_20260909` and Qdrant collection `dqas_c3_validation_20260909`, separate from
application data.

The verification also required two small Java connection fixes in the existing `BE` project:
Hibernate proxy identifiers are now read through `User.getId()`, and authenticated
`StreamingResponseBody` requests allow the container's `ASYNC` continuation dispatch. These do
not change any public Java or FE API.
