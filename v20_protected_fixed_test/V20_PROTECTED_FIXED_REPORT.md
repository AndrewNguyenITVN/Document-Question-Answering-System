# V2.0 Protected Fixed Multimodal Expansion

## 1. Scope

Retrieval-only CPU construction from frozen BGE-M3 and ColPali full rankings. No retriever, reader, OCR, API, model, or GPU was run.

## 2. Research question

At the same five-page budget, are two unique BGE pages more useful than ColPali ranks 4-5 when ColPali ranks 1-3 are protected?

## 3. Frozen inputs

Validation-150 and V1.1/V1.2 commit/tag/hashes were verified before construction. See the experiment manifest.

## 4. Validation status / exposed-set limitation

Validation-150 is an exposed development population. These results are not a final held-out benchmark claim.

## 5. Exact P1 construction

Keep ColPali C1-C3; append the first two BGE-ranked pages not already selected; then append all unused ColPali pages in original order.

## 6. Fair baseline definition

Primary comparison: B1 ColPali top-5 versus P1 ColPali3+BGE2, both with page budget 5.

## 7. Primary metric

Cross-page AllEvidenceRecall@5.

## 8. Overall metrics

| Metric | ColPali top-5 | P1 C3+B2 | Delta |
|---|---:|---:|---:|
| Hit@5 | 86.67% | 85.33% | -1.33 pp |
| Recall@5 | 75.10% | 73.10% | -2.00 pp |
| AllEvidenceRecall@5 | 65.33% | 64.67% | -0.67 pp |
| MRR@5 | 69.84% | 69.48% | -0.37 pp |

## 9. Cross-page results

| Metric | ColPali top-5 | P1 C3+B2 | Delta |
|---|---:|---:|---:|
| Hit@5 | 86.96% | 84.06% | -2.90 pp |
| Recall@5 | 61.82% | 57.47% | -4.35 pp |
| AllEvidenceRecall@5 | 40.58% | 39.13% | -1.45 pp |

## 10. Category results

| Category | n | ColPali Hit/Recall/AllEvidence@5 | P1 Hit/Recall/AllEvidence@5 |
|---|---:|---:|---:|
| single_page | 81 | 86.42% / 86.42% / 86.42% | 86.42% / 86.42% / 86.42% |
| cross_page | 69 | 86.96% / 61.82% / 40.58% | 84.06% / 57.47% / 39.13% |
| text_layout | 71 | 92.96% / 76.98% / 64.79% | 91.55% / 75.90% / 66.20% |
| table | 35 | 82.86% / 74.69% / 68.57% | 80.00% / 68.27% / 60.00% |
| chart_figure | 93 | 86.02% / 74.65% / 64.52% | 86.02% / 72.44% / 62.37% |

## 11. P1 vs ColPali5

Primary delta: -1.45 percentage points.

## 12. Rescue/regression

Overall Hit@5: 4 rescues, 6 regressions.
Overall AllEvidence@5: 6 rescues, 7 regressions.
Cross-page AllEvidence@5: 4 rescues, 5 regressions, net -1.

## 13. Top3 expansion rescue

Hit rescues: 9; complete-evidence rescues: 11.

## 14. BGE gain vs displaced visual evidence

Useful BGE additions: 17 questions; displaced useful ColPali rank4-5 pages: 20 questions; total evidence-page delta: -13.

## 15. Per-document gain distribution

Primary rescues span 4 documents; regressions span 5 documents; maximum rescues from one document: 1.

## 16. Text-availability diagnostic

Descriptive only; it does not alter P1.

- text_bearing (95 QA): Hit@5 81.05% -> 81.05%; AllEvidence@5 56.84% -> 58.95%.
- no_extractable_text (55 QA): Hit@5 96.36% -> 92.73%; AllEvidence@5 80.00% -> 74.55%.

## 17. Statistical analysis

Primary paired-bootstrap 95% CI: [-10.14%, 7.25%]; exact McNemar p=1.000000. Document-cluster bootstrap is reported as robustness analysis.

## 18. Resource cost

Load time 48.68 ms; construction average 0.061272 ms/query; total 11.31 ms; Python peak 2.09 MB; GPU used: false. Deployment still requires both frozen retrievers.

## 19. Reproducibility

Commands and pinned configuration are in README.md and preregistered_config.json.

## 20. Problems/deviations

No algorithmic or statistical deviation. After results, reporting-only completeness was expanded to retain zero-transition documents and cite frozen query telemetry; metrics and decision were unchanged. Deterministic fallback was implemented but not triggered because validation documents exceed five pages.

## 21. Limitations

Development-set result only; no reader ACC/F1; categories overlap; document-cluster inference is descriptive.

## 22. Final decision

**PROTECTED_FIXED_HURTS**

Frozen system context: BGE query average 24.34 ms; ColPali query average 45.16 ms. These are not attributed to CPU fusion.

## 23. Recommendation for V2.1

Freeze P1 as a negative fixed-hybrid baseline. A separately preregistered V2.1 may choose among STOP at ColPali3, VISUAL_EXPAND with ColPali4-5, and TEXT_EXPAND with unique BGE pages. Text availability may be used only as a non-gold feature.

## 24. STOP confirmation

Stopped before V2.1, adaptive routing, reader inference, API evaluation, or system integration.
