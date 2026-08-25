# V2.2 Reader64 Confirmation Report

## 1. Scope
Reader64 development confirmation only; no method, reader, retrieval, or prompt tuning.
## 2. Research question
Does frozen S3 preserve or improve downstream QA versus frozen C5?
## 3. Development-set limitation
Validation-150 is exposed development data, not final held-out evidence.
## 4. Frozen prior milestones
Validation, V1.1/V1.2, V2.0, V2.1 tags and SHA-256 inputs were verified unchanged.
## 5. Exact retrieval systems
C3, C5, frozen P1, and frozen S3 only. P2 was excluded.
## 6. Frozen Reader64
Qwen2.5-VL-3B NF4 double-quant, bfloat16 compute, snapshot `66285546d2b821cf421d4f5eb2576359d3770cd3`, 512 visual tokens/page, max_pixels=401408, max_new_tokens=64, deterministic.
## 7. Frozen evaluator
`gpt-4o-2024-08-06`, temperature 0, official prompt `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`.
## 8. Page ordering
Exact retrieval-policy order was retained; no page-index sorting or reranking.
## 9. Cache/reuse protocol
Reuse required equality of sample, question, ordered pages, PNG hashes, reader revision/config, prompt, budget, and decoding identity.
## 10. Generation completeness
C3/C5/P1 each contain 150 logical predictions; S3 contains 150 identity-verified reused predictions. No silent filtering.
## 11. Retrieval comparison
| Method | Hit | Recall | AllEvidence | ACC | F1 | Pages |
|---|---:|---:|---:|---:|---:|---:|
| C3 | 79.33% | 66.56% | 57.33% | 24.92% | 27.69% | 3 |
| C5 | 86.67% | 75.10% | 65.33% | 23.59% | 25.92% | 5 |
| P1 | 85.33% | 73.10% | 64.67% | 20.26% | 22.26% | 5 |
| S3 | 86.67% | 75.15% | 66.67% | 22.92% | 25.10% | 5 |
## 12. Overall QA metrics
Primary C5 ACC/F1: 23.59%/25.92%; S3: 22.92%/25.10%.
## 13. Cross-page QA metrics
C5 10.14%/11.67%; S3 10.14%/11.57%.
## 14. Category QA metrics
| Category | C5 ACC/F1 | S3 ACC/F1 |
|---|---:|---:|
| single_page | 35.04%/37.11% | 33.81%/35.80% |
| cross_page | 10.14%/11.67% | 10.14%/11.57% |
| text_layout | 26.46%/27.83% | 25.05%/26.16% |
| table | 8.57%/10.00% | 14.29%/16.67% |
| chart_figure | 24.07%/26.18% | 21.92%/23.70% |
## 15. C3 baseline
ACC/F1 24.92%/27.69%.
## 16. C5 baseline
Primary visual baseline; five ordered ColPali pages.
## 17. P1 context
ACC/F1 20.26%/22.26%; context only, never selectable.
## 18. S3 candidate
No-text uses C5; text-bearing uses P1; five pages in both branches.
## 19. Primary S3 vs C5
ACC delta -0.67%; F1 delta -0.82%.
## 20. QA rescue/regression
Rescue 2, regression 3, partial improvement 0, partial regression 0, unchanged 145.
## 21. Retrieval-to-QA conversion
Counts are persisted by diagnostic class: `{"unchanged": 67, "both_sufficient_both_wrong": 60, "retrieval_regression_qa_unchanged_or_better": 10, "retrieval_rescue_qa_unchanged_or_worse": 8, "retrieval_unchanged_qa_changed": 1, "both_sufficient_qa_changed": 4}`.
## 22. Cross-page evidence-rescue analysis
Complete-evidence rescues 4; QA improvements 0; conversion 0.00%.
## 23. Reader-distraction analysis
Candidate cases: 0; diagnostic only, without causal claim.
## 24. Evaluator-sensitivity analysis
Conservative automatic flags: 0; official scores were not changed.
## 25. Statistical analysis
ACC CI [-0.04, 0.02]; F1 CI [-0.040726064517886074, 0.024613861460682174]; McNemar p=1.000000.
## 26. Resource telemetry
C3/C5/P1 unique calls: 150/150/148; peaks and latency distributions are in telemetry.
## 27. Deployment cost interpretation
S3 expected retrieval latency 60.577 ms; reader latency is reported separately.
## 28. Reproducibility
Restartable page, generation, extraction, S3 reuse, analysis, and verification stages are documented in README and manifest.
## 29. Problems/deviations
See acceptance and manifest. Raw predictions were stored separately and remained byte-immutable through extraction.
## 30. Limitations
Exposed 150-QA development set, local 3B reader, API extraction variability, and overlapping evidence categories.
## 31. Pre-final selection rule
S3 requires both 2-pp tolerances, cross-page non-degradation, no supported ACC degradation, and no S3 runtime failure.
## 32. Final V2.2 selection
`SELECT_S3_FOR_FINAL`.
## 33. FINAL_PROTOCOL_FREEZE_DRAFT summary
Draft selects `S3`; it is not yet the final tagged freeze.
## 34. Recommendation for F1.0
Review V2.2, finalize/tag the protocol, then separately construct and audit an unseen document-disjoint population.
## 35. STOP confirmation
No Oracle64, final population, or F1.x run. Pre-verification protocol checks 32/32; final acceptance is 34/34 after adding the test-suite and pip-check flags.
