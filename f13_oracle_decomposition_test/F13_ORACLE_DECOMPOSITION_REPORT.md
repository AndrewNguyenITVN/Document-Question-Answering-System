# F1.3 Oracle64 + Retrieval/Reader Error Decomposition Report

## 1. Scope

Diagnostic-only Oracle64 and frozen-error decomposition on the immutable 150-QA/30-document held-out population.

## 2. F1.2 main-result lock verification

PASS: tag `9d88953c4ff1809803a86fe1182c43e2085780fe` and main lock `367ef19467130fad66891f926fd1bcf98e768ea14137fc8939659a7f2fb35f48`.

## 3. Frozen population

PASS: exact 150 QA, 30 PDFs, audited order and correction registry.

## 4. Oracle definition

Exact ordered audited gold evidence pages; zero-based; variable count; no padding, truncation, retrieval, or reranking.

## 5. Oracle page-count distribution

Min 1; mean 1.73; median 1.0; max 6; counts {'1': 88, '2': 38, '3': 12, '4': 4, '5': 4, '>5': 4}.

## 6. Frozen Reader64

Exact F1.2 Qwen2.5-VL-3B NF4 Reader64 configuration and prompt.

## 7. Frozen evaluator

GPT-4o-2024-08-06 with frozen prompt/config, followed by frozen MMLongBench score_answer.

## 8. Oracle prediction reuse

Unique calls 150; reuse C3/C5/S3 = 0/0/0.

## 9. Oracle generation completeness

150 logical rows; runtime failures 0; OOM 0.

## 10. Oracle raw lock

Committed before GPT extraction in `d4849b90e6030434536a56147f2b7b48131e0c3b`.

## 11. Oracle overall ACC/F1

ACC 33.47%; F1 38.03%.

## 12. Oracle single/cross-page

Single 36.40%/40.34%; cross 29.43%/34.65% ACC/F1.

## 13. Oracle category metrics

| Category | n | ACC | F1 |
|---|---:|---:|---:|
| text_layout | 71 | 36.33% | 40.94% |
| table | 37 | 24.32% | 28.12% |
| chart_figure | 78 | 36.42% | 41.47% |

## 14. C3/C5/S3 vs Oracle joint table

| System | Pages | Condition | ACC | F1 |
|---|---:|---|---:|---:|
| C3 | 3 | retrieved | 23.80% | 28.12% |
| C5 | 5 | retrieved | 21.46% | 24.95% |
| S3 | 5 | retrieved | 22.65% | 25.84% |
| Oracle | variable | audited gold | 33.47% | 38.03% |

## 15. NONE/PARTIAL/COMPLETE distributions

See the central conditioned-QA table below.

## 16. Retrieval-conditioned QA

| System | Condition | n | ACC | F1 |
|---|---|---:|---:|---:|
| C3 | NONE | 36 | 7.50% | 9.64% |
| C3 | PARTIAL | 27 | 13.76% | 15.16% |
| C3 | COMPLETE | 87 | 33.67% | 39.32% |
| C5 | NONE | 21 | 4.76% | 6.90% |
| C5 | PARTIAL | 27 | 14.58% | 16.40% |
| C5 | COMPLETE | 102 | 26.72% | 30.12% |
| S3 | NONE | 23 | 16.09% | 20.56% |
| S3 | PARTIAL | 27 | 13.76% | 16.15% |
| S3 | COMPLETE | 100 | 26.57% | 29.35% |

## 17. Error decomposition

- C3: {'COMPLETE_EVIDENCE_READER_FAILURE_CANDIDATE': 57, 'INCOMPLETE_RETRIEVAL_BUT_QA_CORRECT': 7, 'PARTIAL_EVIDENCE_FAILURE': 23, 'QA_CORRECT_WITH_COMPLETE_EVIDENCE': 30, 'RETRIEVAL_MISS': 33}
- C5: {'COMPLETE_EVIDENCE_READER_FAILURE_CANDIDATE': 74, 'INCOMPLETE_RETRIEVAL_BUT_QA_CORRECT': 5, 'PARTIAL_EVIDENCE_FAILURE': 23, 'QA_CORRECT_WITH_COMPLETE_EVIDENCE': 28, 'RETRIEVAL_MISS': 20}
- S3: {'COMPLETE_EVIDENCE_READER_FAILURE_CANDIDATE': 73, 'INCOMPLETE_RETRIEVAL_BUT_QA_CORRECT': 8, 'PARTIAL_EVIDENCE_FAILURE': 23, 'QA_CORRECT_WITH_COMPLETE_EVIDENCE': 27, 'RETRIEVAL_MISS': 19}

## 18. Bottleneck summary

Oracle64 continuous ACC/F1 gaps versus C3, C5, S3 were 9.66%/9.92%, 12.01%/13.08%, and 10.82%/12.19%. Across frozen systems, wrong answers occurred under NONE/PARTIAL as well as COMPLETE evidence (C3 COMPLETE-wrong 57; C5 74; S3 73). Thus retrieval incompleteness/context composition and reader-side evidence utilization both remained observable contributors; no post-hoc bottleneck threshold or causal claim was used.

## 19. C3 vs C5 context-burden candidates

9 descriptive candidates; no causal distraction claim.

## 20. C5 vs C3 expansion-benefit candidates

5 descriptive candidates.

## 21. C3 vs S3 analysis

{'C3_correct_S3_wrong': 8, 'S3_correct_C3_wrong': 6, 'both_correct': 29, 'both_wrong': 107}

## 22. S3 vs C5 rescue/regression analysis

Frozen counts verified: {'RESCUE': 4, 'REGRESSION': 2, 'PARTIAL_IMPROVEMENT': 1, 'PARTIAL_REGRESSION': 1, 'UNCHANGED': 142}.

## 23. Evaluator sensitivity

2 diagnostic flags; no official score modified.

## 24. Oracle-system paired bootstrap

- Oracle-C3: ACC CI [2.73%, 16.75%]; F1 CI [2.32%, 17.59%].
- Oracle-C5: ACC CI [4.75%, 19.38%]; F1 CI [5.13%, 21.26%].
- Oracle-S3: ACC CI [4.05%, 17.67%]; F1 CI [4.75%, 19.65%].

## 25. Document-cluster robustness

- Oracle-C3: ACC cluster CI [3.59%, 15.34%]; F1 [3.63%, 15.88%].
- Oracle-C5: ACC cluster CI [5.27%, 18.45%]; F1 [5.48%, 20.26%].
- Oracle-S3: ACC cluster CI [4.23%, 16.99%]; F1 [5.17%, 18.77%].

## 26. Oracle latency/VRAM

Avg 4890.97 ms; median 1795.45; p95 32290.79; peak allocated/reserved 22560.80/22834.00 MB.

## 27. Interpretation

Oracle64 continuous ACC/F1 gaps versus C3, C5, S3 were 9.66%/9.92%, 12.01%/13.08%, and 10.82%/12.19%. Across frozen systems, wrong answers occurred under NONE/PARTIAL as well as COMPLETE evidence (C3 COMPLETE-wrong 57; C5 74; S3 73). Thus retrieval incompleteness/context composition and reader-side evidence utilization both remained observable contributors; no post-hoc bottleneck threshold or causal claim was used.

## 28. Deployment implications — descriptive only

F1.3 supplies evidence for a later deployment-freeze milestone; it does not select C3, C5, or S3.

## 29. Limitations

Oracle depends on audited evidence completeness; official score-positive is used as the paired correctness rule; categories overlap; no causal context-distraction claim.

## 30. Reproducibility

Use the preregistered config, committed raw lock, pinned F1.2 tag, exact commands in README, and final analysis tag.

## 31. Problems/deviations

Final verification: 62/62 tests PASS and pip check PASS. Runtime/checkpoint events are recorded in the manifest. No scientific rule or frozen official result was changed.

## 32. Recommendation for next milestone

Review F1.3, then optionally run PC4 post-hoc top-4 paper-comparability analysis; BFULL remains a separate secondary milestone if resources permit.

## 33. STOP confirmation

STOP before PC4, BFULL, deployment selection, or BEAI integration.
