# Deep mode I/O and memory diagnosis - 2026-09-10

## Root cause

The Hugging Face cache junction points to `D:\HuggingFaceCache` on an external USB disk. Fast mode
uses Ollama `qwen3.5:9b`, while Deep uses ColPali and Qwen3-VL. Because the RTX 3060 has 12 GiB of
VRAM, both generators cannot be resident at once. Entering Fast closes the visual workers to free
VRAM and RAM; returning to Deep recreates them.

Qwen3-VL has four shards totaling 16.34 GiB. ColPali's backbone and adapter total 5.54 GiB. The
reader log showed repeated Qwen load times of 63-66 seconds from drive D. This explains the observed
roughly 275 MB/s USB read rate. The final high RAM use came from three distinct resident models,
not an accumulating request leak.

## Changes

- Copied only the active Qwen3-VL, ColPali backbone and adapter snapshots to the ignored NVMe hot
  cache at `C:\Users\Admin\Documents\LuanVan\Code\.local-models` (about 21.88 GiB total).
- Added explicit local model paths to `start.ps1`. The full Hugging Face cache remains on D.
- Made disabled reranking truly lazy. With `RERANKER_ENABLED=false`, CrossEncoder weights are no
  longer constructed.
- Added `readerLoadMs` and visual stream telemetry to separate model loading from generation.

## Measurements on document 65

| Scenario | Total latency | Notes |
| --- | ---: | --- |
| Cold Deep before ColPali hot cache | 53.042 s | Qwen load 22.881 s; generation 8.382 s |
| Fast-to-Deep after full hot cache | 30.638 s | D average 0.03 MB/s; D peak 0.52 MB/s |
| Consecutive warm Deep | 7.993 s | Correct answer and three citations |

The original uncached path previously measured 105.590 seconds. A production Fast request during
this validation took 13.110 seconds cold. Warm requests remain faster.

## Memory findings

- API process working set fell from about 5.35 GiB to 3.76 GiB after the reranker fix, saving about
  1.59 GiB.
- ColPali uses about 5.74 GiB of system RAM while Deep stays warm.
- The Qwen reader process used about 1.50 GiB working set and peaked near 6.83 GiB CUDA allocation.
- Total Python working set during warm Deep was about 11 GiB. It remains stable between consecutive
  requests and is released when Fast closes the visual workers.

The remaining approximately 30-second cold switch is model construction and NF4 quantization. It
cannot be eliminated while preserving both local 9B Fast and local 8B visual Deep on a 12 GiB GPU.
Consecutive questions in Deep avoid this cost. Removing it completely requires a smaller local
model, keeping additional weights in system RAM, or using an external multimodal reader.

## Verification

- Python: 109 tests and 4 subtests passed on the deployed D build.
- AI health returned HTTP 200 after restart.
- Both measured Deep answers were correct and returned three citations.
- Drive D no longer showed sustained model-loading traffic during Fast-to-Deep switching.
