# A3-V2 Independent Confirmation — Final Report

STATUS = INDEPENDENT_A3_V2_CONFIRMED

## Independent population and protocol

- SciEGQA TEST: 320 QA from 64 documents, with 40 QA in each of eight categories.
- Independence audit: zero PDF, arXiv/DOI, title, normalized-text, near-duplicate, or question overlap against the exposed MMLongBench V1 and QASPER populations.
- All retrieval and Qwen raw outputs were hashed and committed before the corresponding gold evidence/reference answers were loaded.
- Reader: Qwen3-VL-8B-Instruct NF4, one call/query, deterministic decoding, 64 output-token cap.
- No external evaluator call was made.

## Retrieval gate

| Arm | Union Hit | Union Recall | Union AllRecall |
|---|---:|---:|---:|
| Frozen A3 text + C3 | 94.69 | 91.25 | 87.81 |
| A3-V2 span+CE text + C3 | 97.81 | 95.47 | 93.13 |

A3-V2 improved union Hit by +3.13 pp, Recall by +4.22 pp, and AllRecall by +5.31 pp. Hit transitions were 11 rescues versus one regression. Every preregistered retrieval gate passed.

## QA result

| Arm | Local token F1 | Local EM | Mean generation | Peak CUDA allocated |
|---|---:|---:|---:|---:|
| A0 | 25.58 | 5.62 | 3033 ms | 6911 MB |
| A3 | 24.90 | 4.69 | 5730 ms | 8330 MB |
| A3_V2 | 30.42 | 8.75 | 6046 ms | 11241 MB |

## Primary A3-V2 versus A3

- F1 delta: +5.52 pp; paired 95% CI [+2.63, +8.36]; document-cluster 95% CI [+2.56, +8.44].
- EM delta: +4.06 pp; paired 95% CI [+1.25, +6.88]; transitions 17/4 rescues/regressions; exact McNemar p=0.0072.
- A3-V2 versus A0: +4.84 F1 and +3.13 EM; both paired and document-cluster F1 CIs exclude zero positively.
- F1 improved/equal/regressed versus A3 on 110/132/78 QA.

The frozen flat-text A3 arm did not improve this independent population: it was -0.68 F1 below A0. The structure-aware cross-encoder arm converted the independent retrieval gain into a statistically supported QA gain over both A3 and A0.

## Engineering result

- Zero OOM, zero CPU offload, zero quality retry.
- Mean Qwen generation: 3.03 s for A0, 5.73 s for A3, and 6.05 s for A3-V2.
- A3-V2 adds about 0.32 s mean generation over A3; frozen retrieval rerank+pack averaged 0.64 s/query.
- Peak CUDA allocated was 11.24 GB for A3-V2 on the RTX 3060 12 GB. It passed, but the remaining VRAM margin is narrow and should be preserved in deployment by running reranker and reader sequentially and releasing reranker memory before Qwen generation.

Category results are descriptive only. Seven of eight categories improved in F1 versus A3; `econ` regressed and should be monitored, without post-hoc routing or TEST tuning.

## Scope of the claim

- Metrics are deterministic local token F1/EM, not the official external SciEGQA judge.
- The evidence supports an independent local-metric confirmation of A3-V2, not a claim about official SciEGQA LLM-judged accuracy.
- Deployment integration and load testing were not evaluated in this scientific milestone.

QUALITY_RESEARCH = STOP
DEPLOYMENT = DEPLOYMENT_NOT_EVALUATED
