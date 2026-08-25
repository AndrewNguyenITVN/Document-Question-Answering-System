# V2.1 Adaptive Protected Retrieval Report

## 1. Scope
CPU-only retrieval-policy development. No retriever, reader, GPU, or API was run.

## 2. Research question
Can a lightweight document-aware controller allocate the two optional page slots among STOP, visual expansion, and text expansion?

## 3. Frozen inputs
Validation-150, audited correction registry, full ColPali/BGE rankings, V2.0 P1, and their recorded SHA-256 hashes were verified.

## 4. Development-set limitation
These 150 QA were previously exposed. All results are development evidence, not unseen/final benchmark claims.

## 5. V2.0 motivation
Fixed text expansion displaced useful visual pages more often than it added useful BGE evidence, motivating selective routing.

## 6. Action space
STOP=C1-C3; VISUAL_EXPAND=C1-C5; TEXT_EXPAND=C1-C3 plus first two unique BGE pages. C1-C3 are invariant and budget is at most five.

## 7. Feature availability
Frozen raw scores were present for every audited top-5 ranking; the preregistered 12-feature set was used.

## 8. Exact feature set
`text_available, document_page_count, overlap_c3_b3, overlap_c3_b5, overlap_c5_b5, bge_unique_top5_count, colpali_gap_1_2_rel, colpali_gap_3_4_rel, colpali_top5_spread_rel, bge_gap_1_2_rel, bge_gap_3_4_rel, bge_top5_spread_rel`. IDs, gold pages, annotations, answers, and query lexical features are excluded.

## 9. Oracle action definition
Development labels lexicographically maximize all-evidence, recall, hit, then minimize pages, with STOP > VISUAL > TEXT tie order.

## 10. GroupKFold design
Five folds grouped by `doc_id`; each QA is predicted exactly once and train/test document intersections are empty.

## 11. Fixed baselines
| Method | Hit | Recall | AllEvidence | Avg pages | Cross AE |
|---|---:|---:|---:|---:|---:|
| S0_STOP_ALWAYS | 79.33% | 66.56% | 57.33% | 3.000 | 28.99% |
| S1_VISUAL_ALWAYS | 86.67% | 75.10% | 65.33% | 5.000 | 40.58% |
| S2_TEXT_ALWAYS | 85.33% | 73.10% | 64.67% | 5.000 | 39.13% |
| S3_TEXT_AVAILABILITY_GATE | 86.67% | 75.15% | 66.67% | 5.000 | 43.48% |
| P2_OOF | 79.33% | 66.56% | 57.33% | 3.000 | 28.99% |

## 12. V2.1a text-availability policy
No-text documents route to visual expansion; text-bearing documents route to text expansion. It always uses five pages.

## 13. V2.1b P2 controller
Fixed depth-2 `DecisionTreeClassifier`, `min_samples_leaf=10`, gini, no class weighting, seed 20260825. Primary values are OOF only.

## 14. Oracle action upper bound
Hit 89.33%, recall 78.16%, all-evidence 69.33%, average pages 3.453. This is diagnostic and unattainable at inference.

## 15. Overall OOF metrics
P2: Hit 79.33%, recall 66.56%, all-evidence 57.33%, average pages 3.000.

## 16. Cross-page OOF metrics
Primary cross-page all-evidence is 28.99%; cross-page recall is 49.04%.

## 17. Category analysis
Text/layout, table, chart/figure, single-page, and cross-page metrics are persisted in `v21_oof_metrics.json` and are analysis-only.

## 18. Action distribution
STOP 150 (100.00%); VISUAL 0 (0.00%); TEXT 0 (0.00%).

## 19. Controller confusion/error analysis
Oracle action accuracy is 77.33%; detailed confusion and six effectiveness/error categories are persisted separately.

## 20. P2 vs ColPali3
Hit regressions: 0; recall regressions: 0. Protected-prefix guard passed.

## 21. P2 vs ColPali5
Hit rescue/regression: 0/11; all-evidence rescue/regression: 0/12.

## 22. P2 vs fixed P1
Hit rescue/regression: 0/9; all-evidence rescue/regression: 0/11.

## 23. Quality-cost frontier
Observed frontier: S0_STOP_ALWAYS, S3_TEXT_AVAILABILITY_GATE, P2_OOF.

## 24. Text-bearing/no-text analysis
Persisted under `subgroups.text_bearing` and `subgroups.no_extractable_text`; these labels were never training targets or gold routing features.

## 25. Statistical analysis
P2-C5 overall Hit delta -7.33%, CI [-0.12, -0.03333333333333333], McNemar p=0.000977. Primary document-cluster result is persisted.

## 26. Per-document behavior
Per-document action and metric summaries are stored in `v21_oof_metrics.json`; GroupKFold prevents document overlap.

## 27. Resource analysis
Feature extraction 0.028446 ms/query; controller 0.007179 ms/query; peak Python memory 0.180 MB; GPU=false.

## 28. Lazy-BGE deployability
`LAZY_BGE_POSSIBLE=false`. Estimated deployment BGE invocation rate: 100.00%. Final tree uses at least one BGE-dependent split; current eager feature protocol requires a BGE query for every question and saves no BGE query cost.

## 29. Final trained controller
Safe JSON payload hash: `92f1ee248ff4938062d7dd859d525d5a64eba71bf971bdff1344073002f736f2`.

```text
|--- colpali_gap_1_2_rel <= 0.07
|   |--- overlap_c3_b3 <= 1.50
|   |   |--- class: STOP
|   |--- overlap_c3_b3 >  1.50
|   |   |--- class: STOP
|--- colpali_gap_1_2_rel >  0.07
|   |--- colpali_gap_3_4_rel <= 0.01
|   |   |--- class: STOP
|   |--- colpali_gap_3_4_rel >  0.01
|   |   |--- class: STOP
```

## 30. Reproducibility
Run `prepare_v21.py`, commit its feature/fold artifacts, then run `run_v21.py`; dependencies are pinned in `requirements.txt`.

## 31. Problems/deviations
The B1 venv lacked sklearn, so the already-installed system Python 3.10.8/sklearn 1.7.2 was used. No dependency download or frozen environment mutation was needed.

## 32. Limitations
Small exposed development population, shallow supervised controller, evidence-page annotation dependency, and no reader-level confirmation.

## 33. Final development decision
`ADAPTIVE_PROTECTED_HURTS` according to the frozen rule.

## 34. Recommendation for V2.2
Do not add reader complexity automatically; retain ColPali5 and use the frozen error analysis to decide a new preregistered hypothesis.

## 35. STOP confirmation
V2.2, final held-out evaluation, reader inference, and integration were not implemented. Acceptance: 41/41 checks passed; 29 tests and pip check passed.
