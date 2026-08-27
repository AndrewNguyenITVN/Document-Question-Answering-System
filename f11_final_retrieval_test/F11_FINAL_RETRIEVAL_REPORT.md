# F1.1 Final Held-Out Retrieval Report

## 1. Scope

Final retrieval-only evaluation on the immutable 150-QA/30-document population. No reader, API evaluator, OCR, agent, or BEAI integration.

## 2. Confirmatory status

Confirmatory only: no development, tuning, policy selection, or post-result method change.

## 3. Frozen protocol verification

Protocol SHA-256 `00615e4409ab664ab95ea6204bf80c2c37d1fa4affcf91f13b7ce9107fee5b6e` and tag/commit verified.

## 4. Frozen population verification

Population SHA-256 `d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099`; exact 150 QA and 30 document order verified.

## 5. Preflight audit integrity

PASS: 24 deterministic visual spot-checks, including all final non-offset records, mixed convention, unchanged, and category coverage; no gold amendment.

## 6. Blind-retrieval / gold-evaluation separation

Phase A used the whitelisted blind input. Raw rankings were hashed and committed in `5dde3b269bfd124807275c61ffd0d7f35e8efeec` before Phase B loaded audited gold.

## 7. Final population text availability

Text-bearing: 27 docs/135 QA; no-text: 3 docs/15 QA. Membership was not changed.

## 8. Frozen BGE implementation

Pinned BGE-M3 dense-only, 512/64 per-page chunks, normalized dot product, MAX chunk-score page aggregation, no OCR.

## 9. Frozen ColPali implementation

Pinned ColPali backbone/adapter, 144 DPI, batch 1, score_multi_vector MaxSim, deterministic page-index tie break.

## 10. Full-ranking persistence

Every full ranking is a complete page permutation, restart-loadable, with per-row and file hashes.

## 11. C3/C5

C3 and C5 are budget views of the same ColPali ranking; ColPali was not rerun separately.

## 12. Equal RRF

Equal one-based RRF with k=60 and frozen tie rules; raw scores are not fused.

## 13. P1

Protected C1-C3 followed by the first two unique BGE pages, deterministic ColPali fallback, and ColPali-order tail.

## 14. S3

No-text documents use C5/full ColPali; text-bearing documents use P1; no additional condition.

## 15. Overall retrieval metrics

| Method | Hit@1 | Hit@3 | Hit@5 | Recall@3 | Recall@5 | AllEv@3 | AllEv@5 | MRR | Budget |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BGE | 32.00% | 58.67% | 67.33% | 48.69% | 58.42% | 40.67% | 51.33% | 46.14% | 5 |
| C3 | 55.33% | 76.00% | n/a | 65.60% | n/a | 58.00% | n/a | 64.22% | 3 |
| C5 | 55.33% | 76.00% | 86.00% | 65.60% | 77.17% | 58.00% | 68.00% | 66.56% | 5 |
| equal_RRF | 44.00% | 72.00% | 81.33% | 59.29% | 69.76% | 50.67% | 60.00% | 58.61% | 5 |
| P1 | 55.33% | 76.00% | 84.67% | 65.60% | 75.23% | 58.00% | 66.67% | 66.12% | 5 |
| S3 | 55.33% | 76.00% | 84.67% | 65.60% | 75.23% | 58.00% | 66.67% | 66.12% | 5 |

## 16. Cross Page results

| Method | n | Hit | Recall | AllEvidence |
|---|---:|---:|---:|---:|
| BGE | 63 | 66.67% | 45.45% | 28.57% |
| C3 | 63 | 74.60% | 49.84% | 31.75% |
| C5 | 63 | 85.71% | 64.68% | 42.86% |
| equal_RRF | 63 | 84.13% | 56.56% | 33.33% |
| P1 | 63 | 84.13% | 61.67% | 41.27% |
| S3 | 63 | 84.13% | 61.67% | 41.27% |

## 17. Single Page results

| Method | n | Hit | Recall | AllEvidence |
|---|---:|---:|---:|---:|
| BGE | 87 | 67.82% | 67.82% | 67.82% |
| C3 | 87 | 77.01% | 77.01% | 77.01% |
| C5 | 87 | 86.21% | 86.21% | 86.21% |
| equal_RRF | 87 | 79.31% | 79.31% | 79.31% |
| P1 | 87 | 85.06% | 85.06% | 85.06% |
| S3 | 87 | 85.06% | 85.06% | 85.06% |

## 18. Text Layout results

| Method | n | Hit | Recall | AllEvidence |
|---|---:|---:|---:|---:|
| BGE | 71 | 73.24% | 61.01% | 52.11% |
| C3 | 71 | 83.10% | 69.30% | 59.15% |
| C5 | 71 | 88.73% | 77.96% | 67.61% |
| equal_RRF | 71 | 84.51% | 71.62% | 60.56% |
| P1 | 71 | 88.73% | 76.27% | 66.20% |
| S3 | 71 | 88.73% | 76.27% | 66.20% |

## 19. Table results

| Method | n | Hit | Recall | AllEvidence |
|---|---:|---:|---:|---:|
| BGE | 37 | 75.68% | 66.89% | 59.46% |
| C3 | 37 | 70.27% | 61.49% | 54.05% |
| C5 | 37 | 78.38% | 68.24% | 59.46% |
| equal_RRF | 37 | 83.78% | 69.59% | 56.76% |
| P1 | 37 | 89.19% | 79.05% | 70.27% |
| S3 | 37 | 89.19% | 79.05% | 70.27% |

## 20. Chart Figure results

| Method | n | Hit | Recall | AllEvidence |
|---|---:|---:|---:|---:|
| BGE | 78 | 62.82% | 56.43% | 51.28% |
| C3 | 78 | 76.92% | 68.03% | 61.54% |
| C5 | 78 | 87.18% | 81.58% | 74.36% |
| equal_RRF | 78 | 80.77% | 71.18% | 62.82% |
| P1 | 78 | 80.77% | 73.59% | 66.67% |
| S3 | 78 | 80.77% | 73.59% | 66.67% |

## 21. Text-bearing/no-text diagnostic

S3 used P1 for 135 QA and C5 for 15 QA. Subgroup metrics are in `outputs/f11_text_availability_diagnostic.json`.

## 22. Primary S3 vs C5

Overall Hit@5 delta -1.33 pp; Recall@5 delta -1.93 pp; AllEvidence@5 delta -1.33 pp. Primary cross-page AllEvidence@5 delta -1.59 pp.

## 23. Mandatory C3 context

C3 uses 3 pages versus 5 for C5/S3. Its Hit@3 is 76.00%, versus C5 Hit@5 86.00% and S3 Hit@5 84.67%.

## 24. Rescue/regression

Hit@5: 8 rescues, 10 regressions. AllEvidence@5: 10 rescues, 12 regressions.

## 25. BGE gain vs displaced visual evidence

Text-bearing mechanism counts: {"both": 2, "displaced_colpali_only": 19, "neither": 91, "useful_bge_only": 23}; total evidence-page delta -8.

## 26. Per-document behavior

AllEvidence rescues span 6 documents; regressions span 11 documents. Maximum one-document rescue share 30.00%.

## 27. Paired bootstrap

Primary cross-page AllEvidence@5 delta 95% CI: [-11.11%, 7.94%].

## 28. McNemar

Primary exact two-sided p=1.000000.

## 29. Document-cluster robustness

Primary cluster 95% CI: [-11.29%, 9.38%].

## 30. Resource telemetry

BGE average query 31.22 ms; ColPali average query 56.72 ms. Full VRAM and index telemetry are persisted.

## 31. S3 deployment-cost interpretation

ColPali is always required; logical BGE invocation rate is 90.00%. Benchmark-wide BGE generation is not presented as S3 deployment cost.

## 32. Persistence/restart

{"bge_embedding_reload_identical": true, "bge_embedding_shape": [31, 1024], "colpali_embedding_reload_identical": true, "colpali_embedding_shape": [24, 1030, 128], "doc_id": "PP_2021.04.22_voting-access_REPORT.pdf", "new_process_cpu_reload": true, "ranking_reload_identical": true}

## 33. Evidence schema for future chatbot core

A zero-based internal page and one-based UI-only mapping example is frozen in `outputs/f11_evidence_schema_example.json`; no BEAI integration was implemented.

## 34. Reproducibility

Use the preregistered config, blind input, two pinned environments, raw-ranking lock, and exact commands in README.

## 35. Problems/deviations

- PyMuPDF emitted non-fatal color-space parse warnings on some PDF objects during native-text extraction/rendering. All 30 documents retained valid page counts, page images, metadata, and complete rankings.
- The upstream PaliGemma processor emitted its informational automatic `<image>`-token insertion warning. The frozen ColPali processor and `score_multi_vector` path were unchanged.
- The first test run exposed a test-only false positive because substring `ocr` occurs inside `m3docrag`. The matcher was restricted to an exact import-name component; no retrieval, metric, or statistical code changed.
- Final verification: 66/66 tests PASS; `pip check` PASS in both pinned environments. No algorithmic/statistical deviation or post-result tuning occurred.

## 36. Limitations

Closed-document answerable-only evaluation; overlapping categories; subgroup and mechanism analyses are descriptive; no Reader64 result in F1.1.

## 37. Final retrieval interpretation

The development retrieval advantage of S3 did not generalize to the final held-out population.

## 38. Recommendation for F1.2

Run frozen Reader64 for C3, C5, and S3 regardless of this retrieval result. Do not add or remove systems.

## 39. STOP confirmation

F1.1 stops before Reader64/F1.2. The frozen policy, population, and primary comparison were not modified.
