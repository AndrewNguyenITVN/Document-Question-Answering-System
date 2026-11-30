# Chatbot runtime optimization - 2026-09-09

## Problem found

The visual benchmark pipeline was being used for every normal chatbot operation. Upload rendered
and encoded every PDF page with ColPali, every query ran visual retrieval, and the Qwen3-VL worker
hard-coded `max_new_tokens=64`. BGE-M3 was also left on CPU after the visual stage. This caused high
CPU load, slow uploads and responses that ended with a length-limit warning.

## Runtime behavior after the change

- Upload performs OCR/chunking and BGE-M3 embedding. `AI_DEVICE=auto` puts BGE-M3 on CUDA. It does
  not create a ColPali index.
- Fast (`thinking=false`) uses the original BEAI text RAG service and Ollama `qwen3.5:9b`. Ollama
  runs the model on the RTX 3060 and retains the original 4096-token answer budget.
- Deep (`thinking=true`) creates the ColPali index lazily, retrieves the top three visual pages and
  uses Qwen3-VL NF4 on CUDA. Its configured answer budget is 1024 tokens and it accepts the latest
  12 conversation messages.
- The coordinator releases an inactive visual worker before Fast mode and avoids expensive CUDA
  garbage collection when no meaningful CUDA allocation exists.

## Measurements on this machine

| Scenario | Before | After | Result |
| --- | ---: | ---: | --- |
| Upload and index public 8-page PDF | 58.931 s | 7.814 s | about 7.5x faster |
| Fast warm total latency | 12.782 s | 7.126 s | about 44% faster |
| Fast warm time to first token | 11.166 s | 5.585 s | about 50% faster |
| Deep cached total latency | benchmark path | 6.418 s | warm visual response |

The long Fast test returned 499 words (3917 characters), four sources and no truncation warning.
The uncached Deep test took 105.590 seconds because it created the visual index and loaded the
reader; its next request took 6.418 seconds. This cold-start cost is expected on a 12 GiB card when
switching between the Ollama and Qwen3-VL models.

## Verification

- Python suite: 107 tests and 4 subtests passed.
- AI, Qdrant, Java OpenAPI and FE each returned HTTP 200 after deployment.
- The temporary test document and its 49 vectors were removed after measurement.
- Existing Java/FE request fields, NDJSON events, citations and all 23 AI API operations remain
  compatible.
