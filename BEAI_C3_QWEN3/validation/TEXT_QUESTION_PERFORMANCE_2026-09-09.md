# Paragraph-only question benchmark

Run date: 2026-09-09 (Asia/Bangkok)

The live `D:\BEAI_C3_QWEN3` deployment was tested with six questions whose answers occur in paragraph text on pages 1-2 of two real PDFs. Table-derived questions were excluded. All three Python 3.10.8 virtual environments and the Hugging Face cache on D were used with offline mode enabled.

| # | Question topic | Answer | Result | Retrieved pages | Required page | Latency |
|---:|---|---|---|---|---:|---:|
| 1 | Critical visual elements | figures, tables, and forms | Correct | 1, 4, 2 | 1 | 12.189 s |
| 2 | PDF parsing library | PyMuPDF | Correct | 7, 2, 5 | 2 | 12.098 s |
| 3 | Caption association cues | semantic and visual cues | Incorrect/partial; expected layout and semantic cues | 2, 4, 5 | 2 | 12.160 s |
| 4 | pdfQA dataset types | syn-pdfQA and real-pdfQA | Correct | 2, 1, 4 | 2 | 12.223 s |
| 5 | syn-pdfQA input categories | financial reporting, research articles, books, sustainability disclosures | Correct | 2, 3, 8 | 2 | 12.590 s |
| 6 | Number of complexity dimensions | Nine | Incorrect; the paper states ten | 2, 1, 8 | 1 | 11.984 s |

## Summary

- Strict answer accuracy: **4/6 = 66.7%**
- Retrieval PageHit@3: **6/6 = 100%**
- Mean end-to-end latency: **12.207 s**
- Median end-to-end latency: **12.175 s**
- Mean reader generation time: **2.359 s**
- Peak CUDA allocation: **6,844 MiB**

The text-only sample improves strict answer accuracy from 50% on the mixed table/text test to 66.7%. Retrieval found every required page. Both remaining errors occurred after successful retrieval, so the reader's visual text interpretation and distinction between nearby concepts are the current quality limit.

Raw results: `text-question-performance.json`.
