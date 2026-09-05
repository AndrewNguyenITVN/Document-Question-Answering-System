# A3-V2 Final Full-Corpus Robustness and Deployment Report

## Final decision

- Scientific state: `INDEPENDENT_A3_V2_CONFIRMED` (unchanged).
- MMLongBench scope: `POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS` on a reused/exposed population; not independent confirmation.
- Deployment: `DEPLOYMENT_PASS_WITH_CONSTRAINTS` on the current RTX 3060 12 GB host.
- Production policy: concurrency 1 only; reranker and Qwen GPU residency must remain sequential and mutually exclusive.
- `QUALITY_RESEARCH = STOP`; `FINALIZATION = COMPLETE`; no A3-V3.

A3-V2 remains the final thesis research system because it is the only hybrid update independently confirmed on SciEGQA. The reused MMLongBench full-corpus result does not demonstrate a QA gain over frozen A3, but it also does not show a statistically supported regression.

## Evidence hierarchy

1. Independent confirmation: SciEGQA TEST 320: A3-V2 vs A3 +5.521 pp local token F1 and +4.062 pp exact match; paired and document-cluster F1 CIs [2.6340646765190185, 8.360524750046762] / [2.5620275842936113, 8.444921408246786] pp both excluded zero positively.
2. Reused MMLongBench robustness: descriptive/retrospective only; it cannot promote or revoke the independent result.
3. Engineering validation: full 1,091 sequential run on the actual deployment hardware.

## MMLongBench full-corpus quality

| Arm | Answerable ACC | Answerable F1 | Full ACC | Full F1 | Unanswerable ACC |
|---|---:|---:|---:|---:|---:|
| A0: C3 + Qwen3 | 29.138% | 34.834% | 39.945% | 33.533% | 77.459% |
| A3: C3 + flat text | 31.650% | 37.104% | 41.712% | 35.696% | 76.639% |
| A3-V2: C3 + structure-aware reranked text | 31.388% | 37.079% | 41.142% | 35.566% | 75.000% |

Primary answerable-847 comparisons:

- Versus A0: ACC +2.250 pp, F1 +2.245 pp; paired ACC/F1 CI [+0.237, +4.299] pp / [-0.043, +4.584] pp; document-cluster ACC/F1 CI [+0.071, +4.466] pp / [-0.118, +4.676] pp; rescues/regressions 49/30, McNemar p=0.042165. Classification: `RETROSPECTIVE_GAIN_DIRECTIONAL`.
- Versus A3: ACC -0.262 pp, F1 -0.025 pp; paired ACC/F1 CI [-2.094, +1.590] pp / [-2.095, +2.076] pp; document-cluster ACC/F1 CI [-2.339, +1.832] pp / [-2.412, +2.378] pp; rescues/regressions 31/33, McNemar p=0.900653. Classification: `RETROSPECTIVE_NO_GAIN`.

`RETROSPECTIVE_NO_GAIN` versus A3 means no demonstrated incremental gain. The observed -0.025 pp F1 is negligible, both CI families span zero, and McNemar is non-significant; it is not evidence that A3-V2 is materially worse.

## Retrieval conversion

A3-V2 improved text EvidenceHit/Recall/AllEvidenceRecall by +7.160 pp / +7.603 pp / +7.279 pp over A3. C3-union gains were +2.148 pp / +3.283 pp / +3.819 pp. Union hit transitions were 32/14.

The retrieval update therefore worked as designed, but its additional evidence did not improve aggregate QA beyond A3 on this reused corpus. The likely system bottleneck is evidence utilization/context competition in the fixed 8B reader, not retrieval coverage alone. This is an inference from the paired retrieval and QA results, not a new causal experiment.

## Answerable subgroup diagnostics (A3-V2 minus A3)

Subgroups are nonexclusive and descriptive only.

| Subgroup | n | ACC delta | F1 delta |
|---|---:|---:|---:|
| single_page | 478 | -0.910 pp | -0.622 pp |
| cross_page | 360 | +0.592 pp | +0.849 pp |
| text_layout | 379 | -0.167 pp | -0.253 pp |
| table | 217 | -1.063 pp | -0.722 pp |
| chart_figure | 463 | +0.749 pp | +1.236 pp |

The structure-aware update was directionally better on cross-page and chart/figure questions, while single-page and table rows were directionally lower. No post-hoc router or subgroup-specific policy is introduced.

## Evaluator integrity

Exactly 1,091 frozen payloads were evaluated with `gpt-4o-2024-08-06`. The run used 1441 total attempts with 350 transport retries; every successful row passed the frozen parser, maximum attempts for a successful payload was 3, quality retries/manual edits were 0/0, and no gold/reference/PDF/image/document text/evidence/metadata was transmitted. Raw evaluator outputs were committed before local gold scoring.

## Current-hardware deployment

The full run completed 1091/1091 requests with 0 failures, 0 OOM, and CPU offload=false.

- Total pipeline mean/P50/P95/P99: 4756.93 / 4667.00 / 9429.49 / 10087.47 ms.
- Peak CUDA allocated/reserved: 10526.81 / 10974.00 MB.
- Exact 64-token diagnostic: 101/1091 (9.26%).
- Warm-100 mean total latency A0/A3/A3-V2: 2166.72 / 3945.41 / 4749.44 ms.
- Sustained sequential memory growth: 0.00 MB allocated and 0.00 MB reserved across 1,091 requests.
- Concurrency 2 is unsupported because 3/20 outputs changed relative to deterministic sequential hashes, despite no OOM.
- Cold-start timing was not measured because the user explicitly waived it; no cold-start claim is made.
- Frozen C3 and dense top-20 candidate generation were reused, so their online latency is outside the warm benchmark scope.

## Final limitations and stop condition

- The MMLongBench population was exposed and reused across earlier milestones; all current quality and significance statements are retrospective robustness evidence.
- The independent SciEGQA result uses deterministic local token F1/EM, not its external official LLM judge.
- The frozen configuration contains a disclosed 39-vs-40-character ColPali adapter revision metadata typo; the exact locked C3 input artifact was reused, so the typo was outside execution.
- A3-V2 has narrow VRAM margin and is slower than A3; deployment must preserve the validated single-request lifecycle.
- No additional quality treatment, prompt tuning, router, token-cap change, or A3-V3 is authorized. The next work is chatbot/product integration and operational validation.

STOP.
