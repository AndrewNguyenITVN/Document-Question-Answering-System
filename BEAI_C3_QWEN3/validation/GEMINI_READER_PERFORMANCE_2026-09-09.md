# Gemini reader A/B test

Run date: 2026-09-09 (Asia/Bangkok)

Gemini was tested as an external reader over the exact top-three page images retrieved by ColPali. The live backend remained configured with the local Qwen3-VL reader. The API key was loaded from `.env` and was not written to logs or result artifacts.

## Configuration

- Model: `gemini-3.7-flash`
- Minimum request interval: 15 seconds
- Retrieval input: existing ColPali top-three page images
- Documents: public test-dataset papers only

## First pass

| # | Topic | Result | Reader time | Input tokens | Output tokens |
|---:|---|---|---:|---:|---:|
| 1 | Critical visual elements | Correct | 9.443 s | 3,560 | 31 |
| 2 | PDF parsing library | Correct | 32.155 s | 3,559 | 44 |
| 3 | Caption association cues | Truncated after `layout cues`; strict failure | 11.640 s | 254 | 23 |
| 4 | pdfQA dataset types | Correct | 8.136 s | 3,529 | 91 |
| 5 | syn-pdfQA input categories | Correct after one HTTP 503 retry | 42.021 s | 3,531 | 53 |
| 6 | Complexity dimensions | Correct: `ten (10)` | 19.206 s | 255 | 17 |
| 7 | Table caption similarity and table BBA | Correct: `0.93` and `96%` | 23.214 s | 3,568 | 50 |

- First-pass strict accuracy: **6/7 = 85.7%**
- Mean reader time: **20.831 s**
- Median reader time: **19.206 s**
- Total first-pass input tokens: **18,256**
- Total first-pass output tokens: **309**

## Retry of the truncated case

The caption-cue question was repeated once. Gemini returned both `layout cues` and `semantic cues`, so all seven questions had a correct answer after one targeted retry. The retry took 19.679 seconds, used 3,557 input tokens and 50 output tokens, and itself encountered one recoverable HTTP 503 before succeeding.

## Comparison

- Local Qwen3-VL paragraph-only strict accuracy: **4/6 = 66.7%**
- Gemini on the same six paragraph questions: **5/6 = 83.3% first pass**, **6/6 after retry**
- Qwen3-VL failed the table question; Gemini answered it correctly on the first pass.
- Local Qwen3-VL mean generation time: **2.359 s**
- Gemini mean first-pass reader time: **20.831 s**

Gemini materially improves answer accuracy, especially for the table and the distinction between ten dimensions and nine datasets. Its response latency is much higher and variable, with observed HTTP 503 retries. A production/demo integration should keep automatic retry and clearly identify Gemini as the external reader.

Raw results: `gemini-reader-performance.json`.
