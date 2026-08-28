# BFULL C3 Full MMLongBench-Doc V1 Report

## 1–6. Scope, status, freeze, dataset and metric safety

BFULL is a secondary, post-confirmatory full-benchmark robustness analysis of the already-frozen C3 deployment policy. It is not held-out and does not supersede final150. D1 was tagged before BFULL. The exact V1 snapshot contains 1,091 QA and 135 PDFs. C3-only was run. Full-dataset Hit/Recall/AllEvidence are not reported because raw evidence-page annotations are not fully audited and use mixed numbering conventions.

## 7–10. ColPali indexing, cache, rankings and retrieval lock

All 135 PDFs were indexed/validated; 30 exact cache hits and 105 misses were recorded. Complete page permutations and frozen C1–C3 inputs were persisted for 1,091 QA and locked before Reader64.

## 11–14. Frozen Reader64, raw lock and evaluator

Frozen Qwen2.5-VL-3B NF4 Reader64 completed 1,091/1,091 logical predictions. Raw output was committed and locked before gold evaluation. Frozen `gpt-4o-2024-08-06` extraction completed 1,091 calls with request metadata.

## 15–17. Overall, answerable and unanswerable

| Population | n | ACC | F1 |
|---|---:|---:|---:|
| Overall | 1091 | 28.68% | 23.61% |
| Answerable | 847 | 21.95% | 25.50% |
| Unanswerable | 244 | 52.05% | 0.00% |

Descriptive normalized `Not answerable` prediction rate: 52.05%.

## 18–20. Answerable categories and exposure diagnostic

| Category | n | ACC | F1 |
|---|---:|---:|---:|
| single_page | 478 | 29.24% | 33.32% |
| cross_page | 360 | 12.54% | 14.85% |
| text_layout | 379 | 22.85% | 25.93% |
| table | 217 | 16.64% | 19.79% |
| chart_figure | 463 | 19.78% | 23.18% |

Frozen-registry descriptive groups: exposed 311 QA, ACC 31.18%, F1 23.54%; previously unexposed-at-development-time 780 QA, ACC 27.68%, F1 23.63%.

## 21. Document robustness

Document-macro ACC/F1: 29.12%/24.08%. Zero-correct documents: 17; at least one positive-score answer: 118.

## 22–27. Latency, indexing and stability

| Measure | Value |
|---|---:|
| Reader mean/median | 5171.70/4933.95 ms |
| Reader P95/P99/max | 6601.28/7814.45/8721.74 ms |
| Retrieval mean/median/P95/max | 46.59/42.27/71.08/598.91 ms |
| Peak CUDA alloc/reserved | 7719.25/8010.00 MB |
| OOM/failure/restart | 0/0/0 |
| Render/embedding total | 302.89/2182.31 s |

CUDA allocator values are not physical dedicated-VRAM measurements under Windows WDDM.

## 28–29. Bootstrap uncertainty

QA and document-cluster 10,000-draw CIs are preserved in `outputs/bfull_bootstrap.json`; no between-system significance was run.

## 30. Final150 context

| Population | n | ACC | F1 |
|---|---:|---:|---:|
| Final150 | 150 | 23.80% | 28.12% |
| BFULL answerable | 847 | 21.95% | 25.50% |
| BFULL overall | 1091 | 28.68% | 23.61% |

This comparison is descriptive only; populations differ and are not treated as independent or paired.

## 31–36. Comparability, reproducibility, deviations, limitations, interpretation and STOP

BFULL is not an exact M3DocRAG reproduction: it uses top-3, Qwen2.5-VL-3B NF4, different hardware and evaluation. PC4 remains the page-budget comparison.

Operational deviations: the first ColPali startup attempted a blocked Hugging Face HEAD request and was stopped before ranking; pinned local snapshot paths were then used offline. During evaluator-stage analysis, nine answerable samples with empty evidence-page lists and seven unanswerable samples with non-empty page lists showed that answerability must follow the official gold answer, while single/cross labels are reported only when page-list cardinality is defined. Neither issue changed retrieval, Reader outputs, policy, prompt or scores.

BFULL overall ACC is higher than final150 because BFULL includes unanswerable QA; the answerable-only ACC/F1 are modestly below final150. Since BFULL is not held-out, it does not supersede final150 or prove C3 globally optimal.

BFULL did not change the frozen C3 deployment policy or any F1.0/F1.1/F1.2/F1.3/PC4 scientific result. No C4/C5/S3/Oracle/agent/OCR/BEAI/DocumentChatCore execution occurred inside BFULL. STOP.
