# TEXT-A3-V2-P1E-OCR-RANK-PRE — OCR Candidate Compression Headroom Audit

## Status

- Scientific status: `GOLD_ORACLE_UPPER_BOUND_NOT_DEPLOYABLE`
- Primary case: `CASE_D`
- Exact interpretation: `NONREDUNDANT_SEMANTIC_RANKING_HEADROOM_ONLY`
- Exact decision: `TEXT_A3_V2_P1E_OCR_RANK_PRE_STOP_OCR_BRANCH`
- Exact next milestone: `CLOSE OCR BRANCH — RETAIN CURRENT FROZEN TEXT PIPELINE`
- Rank-1 candidate engine: `null`
- No selector or deployment treatment was implemented.

## Provenance and firewall

The audit branched from frozen OCR-1 commit `2355e71a15fe506ec953d729edd56ac3f5ca8b90`. The OCR-1 result lock, OCR raw/page-text/chunk artifacts, Paddle/Tesseract document embeddings, C3 manifest, R0 population, and all frozen baseline metrics reproduced exactly. The preregistration was committed before any oracle aggregate was computed.

No OCR, reader, ColPali, sparse, RRF, reranker, multivector, OpenAI, GPT, Qwen, Ollama, external inference, dataset upload, manual review, answer-string analysis, ACC/F1 analysis, or selector implementation occurred. OCR-1 had not persisted exact query embeddings or rank lists, so the protocol-authorized single deterministic recomputation of exactly 838 BGE-M3 query embeddings was performed. Native and OCR chunk embeddings were not rebuilt.

## Baseline replay

| Arm | EvidenceHit | EvidenceRecall | AllEvidenceRecall |
|---|---:|---:|---:|
| D0 C3 union | 0.8221957041 | 0.7211244503 | 0.6336515513 |
| PA C3 union | 0.8400954654 | 0.7397324798 | 0.6503579952 |
| TB C3 union | 0.8377088305 | 0.7391903509 | 0.6515513126 |
| PA raw @20 | 0.9379474940 | 0.8979742016 | 0.8436754177 |
| TB raw @20 | 0.9379474940 | 0.8966811132 | 0.8436754177 |

All five baseline rows matched the frozen OCR-1 values exactly before oracle analysis.

## Populations

| Population | n |
|---|---:|
| audited | 838 |
| R0 | 198 |
| non-R0 | 640 |
| P_C3_ZERO_HIT | 193 |
| P_C3_INCOMPLETE | 357 |
| P_C3_COMPLETE | 481 |

The protocol's expected `n=357` beside `P_C3_ZERO_HIT` does not match the literal frozen definition. Under the frozen metrics, 357 is `P_C3_INCOMPLETE`; literal zero-hit is 193. This was recorded as a non-scientific population-label deviation and was not hard-coded.

## Rank diagnostics

Among the 357 samples with missing C3 gold pages, first missing-gold ranks were:

| Engine / diagnostic | 1–3 | 4–5 | 6–10 | 11–20 | MISS@20 |
|---|---:|---:|---:|---:|---:|
| PA raw | 132 | 50 | 56 | 49 | 70 |
| TB raw | 130 | 46 | 60 | 51 | 70 |
| PA after C3-page exclusion | 171 | 40 | 46 | 30 | 70 |
| TB after C3-page exclusion | 167 | 38 | 50 | 32 | 70 |

Current packed top-3 redundancy was substantial but not sufficiently causal:

| Engine | selected chunks | unique pages | slots on C3 pages | redundant-slot rate | samples with redundancy |
|---|---:|---:|---:|---:|---:|
| PA | 2,394 | 2,286 | 1,086 | 45.3634% | 647/838 (77.2076%) |
| TB | 2,394 | 2,287 | 1,081 | 45.1546% | 649/838 (77.4463%) |

Avoidable top20→top3 complementarity loss occurred in 159 PA samples and 161 TB samples. C3 redundancy was associated with 104/159 (65.41%) PA and 109/161 (67.70%) TB losses. However, simple C3-page exclusion promoted missing gold from ranks 4–20 into top-3 in only 39/159 (24.53%) PA and 37/161 (22.98%) TB cases, far below the preregistered 50% selector-headroom gate.

The sequential decomposition was:

| Engine | D1 C3-redundancy promotable | D2 nonredundant ranking loss | total |
|---|---:|---:|---:|
| PA | 39 | 120 | 159 |
| TB | 37 | 124 | 161 |

Dense score-gap medians were 0.0287612 (PA) and 0.0299000 (TB). PA P25/P75/P90/P95 were 0.0140266/0.0452175/0.0800339/0.0973513; TB values were 0.0140314/0.0488253/0.0857896/0.1016916. The best missing-gold raw rank median was 7 for both engines, while the median number of higher-ranked candidates on C3 pages was only 2.

## Gold-oracle upper bounds

The C3-aware oracle exhaustively enumerated every feasible subset of at most three candidates from each exact dense top-20 pool under the frozen 1024-token packing contract.

| Engine | scope | EvidenceHit | EvidenceRecall | AllEvidenceRecall |
|---|---|---:|---:|---:|
| PA | text | 0.8019093079 | 0.6919105755 | 0.5811455847 |
| PA | C3 union | 0.9379474940 | 0.8857531887 | 0.8210023866 |
| TB | text | 0.8054892601 | 0.6907456704 | 0.5787589499 |
| TB | C3 union | 0.9379474940 | 0.8841791462 | 0.8198090692 |

Both engines produced 287 complementary hits (34.2482% overall; 80.3922% conditional over 357 incomplete-C3 samples). PA added 439 new gold pages beyond C3 and TB added 434.

The secondary text-only oracle obtained:

| Engine | EvidenceHit | EvidenceRecall | AllEvidenceRecall |
|---|---:|---:|---:|
| PA | 0.9164677804 | 0.8450927553 | 0.7732696897 |
| TB | 0.9152744630 | 0.8425356465 | 0.7720763723 |

Oracle deltas versus D0 union were PA +11.5752/+16.4629/+18.7351 pp and TB +11.5752/+16.3055/+18.6158 pp for Hit/Recall/AllRecall. Versus current OCR packed arms, PA gained +9.7852/+14.6021/+17.0644 pp and TB gained +10.0239/+14.4989/+16.8258 pp.

Current capture ratios of the D0→oracle opportunity were PA 0.1546/0.1130/0.0892 and TB 0.1340/0.1108/0.0962 for Hit/Recall/AllRecall. Complementary-hit capture was 0.1846 PA and 0.1744 TB.

Oracle system rescue counts were:

| Engine | Hit rescues | Recall rescues | AllRecall rescues |
|---|---:|---:|---:|
| PA | 82 | 213 | 143 |
| TB | 84 | 212 | 141 |

Against raw top-20, oracle3 had zero Hit gap. Fixed K=3 left PA Recall/AllRecall gaps of -1.2221/-2.2673 pp and TB gaps of -1.2502/-2.3866 pp.

## Gates and interpretation

Both PA and TB strongly passed the unchanged original OCR-1 system gates under the non-deployable gold oracle. Both failed `SELECTOR_HEADROOM_SUPPORTED` solely because the C3-exclusion promotable fractions, 24.53% and 22.98%, were below 50%.

Therefore the audit is `CASE_D`: theoretical fixed-budget headroom is large, but most residual loss is nonredundant semantic ranking loss rather than loss explainable by runtime-visible C3 page redundancy. Given the prior negative P1C/P1A ranking studies, this result does not justify automatically launching another selector or reranker.

OCR-1 administrative comparison found `ADMINISTRATIVE_LABEL_ROUTING_DEVIATION`: its preregistration omitted explicit final interpretation/decision/next-routing fields. Scientific thresholds and metrics were unchanged, OCR was not rerun, and no historical artifact was modified.

## Engineering

- Artifact loading: 2.247844 s
- Authorized query embedding recomputation: 22.428966 s
- Rank reconstruction: 6.438379 s
- Oracle enumeration: 251.337009 s
- Total wall time: 283.183401 s
- Peak RSS: 2,709.86 MiB
- Subsets evaluated: 1,883,663
- Feasible subsets: 1,679,206
- Per sample-engine enumeration: mean 1,123.90; median 1,351; P95 1,351
- Deployment-latency claim: false

## Final route

`TEXT_A3_V2_P1E_OCR_RANK_PRE_STOP_OCR_BRANCH`

`CLOSE OCR BRANCH — RETAIN CURRENT FROZEN TEXT PIPELINE`

STOP.
