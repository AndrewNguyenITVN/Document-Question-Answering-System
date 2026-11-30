# Two-PDF performance check — 2026-09-09

The backend was launched from `D:\BEAI_C3_QWEN3` using the three virtual environments created
inside that directory. The run used the isolated Qdrant collection
`dqas_c3_two_pdf_20260909` and the NVIDIA GeForce RTX 3060 12 GiB.

## Indexing

| PDF | Pages | Text chunks | Time |
|---|---:|---:|---:|
| Lightweight and Production-Ready PDF Visual Element Parsing | 8 | 49 | 40.254 s |
| pdfQA | 14 | 68 | 48.736 s |

## Questions

| # | Result | Retrieved pages | Expected page | End-to-end | Answer |
|---:|---|---|---:|---:|---|
| 1 | Incorrect reader value | 6, 5, 7 | 6 | 26.530 s cold | Caption similarity: 96%, Table bounding-box accuracy: 96%. |
| 2 | Correct | 6, 1, 2 | 1 | 11.633 s warm | over 2x |
| 3 | Correct | 2, 3, 8 | 3 | 13.567 s warm | After filtering, 1,982 QA pairs remain in syn-pdfQA and 2,041 QA pairs remain in real-pdfQA. |
| 4 | Incorrect reader value | 2, 1, 8 | 1 | 11.654 s warm | Nine |

Expected answer 1 was caption similarity `0.93` and table bounding-box accuracy `96%`.
Expected answer 4 was `10` complexity dimensions.

## Summary

- Page Hit@3: 4/4 (100%). Retrieval found the answer-bearing page for every question.
- Exact factual answer check: 2/4 (50%). Both misses occurred in the Qwen3-VL reader after
  successful retrieval.
- Mean end-to-end latency: 15.846 s.
- Median end-to-end latency: 12.611 s.
- First cold query: 26.530 s, including Qwen3-VL load.
- Warm-query mean: 12.285 s.
- Reader generation itself took 2.028–3.614 s per query; most warm latency was CPU ColPali query
  encoding and page scoring.
- Peak CUDA allocation reported by the reader was about 6.83–6.85 GiB. `nvidia-smi` showed about
  8.05 GiB resident while the service and reader were active.

## Hardware incident

Immediately after the completed four-question run, Windows disconnected the external USB volume
`D:`. System events reported NTFS event 50/140 (delayed write failed / transaction log could not
be flushed) and disk event 51 for `\Device\Harddisk1\DR2`. The backend was stopped to prevent
further writes. The source mirror and this report remain safe on `C:`. The deployment on `D:` must
be verified again after reconnecting the external drive because Windows explicitly reported that
some pending data may have been lost.
