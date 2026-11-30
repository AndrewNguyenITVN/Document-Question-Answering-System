# Two-PDF rerun after moving the Hugging Face cache to D:

Run date: 2026-09-09 (Asia/Bangkok)

## Runtime

- Deployment: `D:\BEAI_C3_QWEN3`
- API environment: `.venv_api` (Python 3.10.8)
- Retriever environment: `.venv_retriever` (Python 3.10.8, Transformers 4.49.0)
- Reader environment: `.venv_reader` (Python 3.10.8, Transformers 4.57.6)
- Hugging Face cache: `C:\Users\Admin\.cache\huggingface` junction to `D:\HuggingFaceCache`
- Offline validation: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`
- Retriever: `vidore/colpali-v1.2`, MaxSim top 3 pages
- Reader: `Qwen/Qwen3-VL-8B-Instruct`, NF4 double quantization, BF16 compute
- GPU: NVIDIA GeForce RTX 3060 12 GiB

## Documents

| Document | Pages | Text chunks | Index time |
|---|---:|---:|---:|
| Lightweight PDF Visual Element Parsing | 8 | 49 | 58.931 s |
| pdfQA | 14 | 68 | 51.785 s |

Both documents reached `READY` in a fresh Qdrant collection and a fresh visual storage directory.

## Questions

| # | Result | Retrieved pages | Expected page in top 3 | End-to-end | Answer |
|---:|---|---|---|---:|---|
| 1 | Incorrect | 6, 5, 7 | Yes (rank 1) | 45.280 s cold | `Caption similarity: 96%, Table bounding-box accuracy: 96%.` Expected `0.93` and `96%`. |
| 2 | Correct | 6, 1, 2 | Yes (rank 2) | 12.053 s | `over 2x` |
| 3 | Correct | 2, 3, 8 | Yes (rank 2) | 14.192 s | `1,982` and `2,041` |
| 4 | Incorrect | 2, 1, 8 | Yes (rank 2) | 12.005 s | `Nine`. The paper states `ten complexity dimensions`; nine refers to the source datasets. |

## Summary

- Answer exact-match accuracy: **2/4 = 50%**
- Retrieval PageHit@3: **4/4 = 100%**
- Mean end-to-end latency: **20.883 s**
- Median end-to-end latency: **13.123 s**
- Cold first query: **45.280 s**
- Warm mean (queries 2-4): **12.750 s**
- Reader generation times: 3.564 s, 2.329 s, 4.011 s, 2.129 s (mean **3.008 s**)
- Peak reader CUDA allocation: **6,850 MiB**

The Hugging Face cache migration is functional: all models loaded with network access disabled. Warm latency remains close to the pre-migration run (12.750 s versus 12.285 s). The cold query increased from 26.530 s to 45.280 s because model weights were loaded from the D drive. Retrieval found the correct page for every question, while the remaining errors are visual reading/reasoning errors in the Qwen3-VL reader.

Raw results: `two-pdf-performance.json`.
