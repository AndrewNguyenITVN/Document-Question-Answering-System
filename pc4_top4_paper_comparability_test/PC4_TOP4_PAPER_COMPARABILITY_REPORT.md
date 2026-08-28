# PC4 Top-4 Paper-Comparability Report

## 1–4. Scope, post-hoc status, frozen verification, motivation

PC4 is POST-HOC / EXPLORATORY. It evaluates the paper-motivated four-page budget and does not alter F1.0–F1.3. All frozen tags, hashes, 150 QA, 30 PDFs and order passed fail-closed verification.

## 5–6. C4 construction and prefix verification

C4 was sliced from the frozen F1.1 full ColPali ranking without a retrieval rerun or gold use. C3 == C4[:3] and C4 == C5[:4] passed for 150/150 samples.

## 7–14. Retrieval, QA and joint comparison

C4: Hit@4 82.67%, Recall@4 73.37%, AllEvidence@4 64.67%, MRR@4 65.89%.

| System | Pages | Hit | Recall | AllEvidence | ACC | F1 |
|---|---:|---:|---:|---:|---:|---:|
| C3 | 3 | 76.00% | 65.60% | 58.00% | 23.80% | 28.12% |
| C4 | 4 | 82.67% | 73.37% | 64.67% | 22.79% | 26.61% |
| C5 | 5 | 86.00% | 77.17% | 68.00% | 21.46% | 24.95% |

## 15–19. Category metrics

| Category | n | ACC | F1 |
|---|---:|---:|---:|
| single_page | 87 | 28.31% | 32.62% |
| cross_page | 63 | 15.18% | 18.05% |
| text_layout | 71 | 25.13% | 29.02% |
| table | 37 | 18.92% | 22.58% |
| chart_figure | 78 | 19.86% | 23.30% |

## 20. Retrieval-conditioned C4 QA

| Condition | n | ACC | F1 |
|---|---:|---:|---:|
| NONE | 26 | 7.44% | 10.19% |
| PARTIAL | 27 | 7.41% | 8.16% |
| COMPLETE | 97 | 31.19% | 35.60% |

## 21–24. Transitions and candidates

C3→C4: rescue 4, regression 6, partial improvement 1, partial regression 0.
C4→C5: rescue 3, regression 5. These are associations, not causal distraction claims.

## 25–26. Exploratory statistics

C4−C3 ACC -1.01%, 95% paired CI [-0.050098039215686285, 0.029901960784313647]; F1 -1.51%, CI [-0.06118650568242487, 0.030968209188712403]. Document-cluster results are stored verbatim in `outputs/pc4_significance.json`.

## 27–28. Same-population latency and CUDA/OOM

| System | Pages | Avg ms | Median | P95 | Max | Peak alloc/reserved MB |
|---|---:|---:|---:|---:|---:|---:|
| C3 | 3 | 5100.97 | 4928.60 | 6339.15 | 7292.56 | 7639.58/7926.00 |
| C4 | 4 | 8672.38 | 8220.44 | 10588.59 | 11829.07 | 11655.10/11902.00 |
| C5 | 5 | 37517.79 | 36178.13 | 43537.50 | 47475.61 | 16789.23/17054.00 |

C4 OOM/failure/restart: 0/0/0.

## 29. Paper comparability

PC4 matches the original M3DocRAG page budget (top-4) structurally, but is not an absolute numerical reproduction: reader/model version, hardware, final-held-out subset and evaluation setup differ.

## 30–35. Deployment evidence, limitations, reproducibility, deviations, interpretation, next review

Observed descriptive case: **CASE_B**. No deployment was selected. Raw deltas and all configuration hashes are preserved. The only operational issue was that pytest was initially absent; pytest 9.1.1 was installed for acceptance testing, without changing the scientific protocol. The next milestone may review quality, latency, allocator telemetry, stability, implementation complexity and citation behavior before deployment freeze.

## 36. STOP confirmation

PC4 did not modify F1.0/F1.1/F1.2/F1.3 frozen conclusions, retrieval policies, reader configuration, evaluator, population, or official scores. No BFULL, BEAI, agent, extra top-k, deployment selection or DocumentChatCore work was performed.

The immutable lock and its SHA-256 are stored in `outputs/PC4_MAIN_RESULTS_LOCK.json` and the experiment manifest.
