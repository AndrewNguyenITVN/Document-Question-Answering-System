# R5.0P — Non-Final ROI Preparation Report

## 1. Status

`R5_0P_PREPARATION_PASS`

## 2. Procedural-Recovery Rationale

R5.0P is a separately approved procedural recovery milestone. It creates a frozen non-final single-ROI technical population using the already-fixed ROI policy. It does not retroactively change the locked R5.0 decision.

## 3. Locked R5.0 Status

R5.0 remains `R5_0_TECH_POPULATION_UNAVAILABLE`. The stop occurred because no pre-existing non-final ROI selection population existed, not because single-ROI hardware, latency, output reliability, or scientific quality had been tested and failed.

## 4. Provenance

R1/R2/R3B-A tags, R3C/R4 states, R5-PRE SHA, R5.0 commit and R5.0 lock SHA all passed.

## 5. Scope

Preparation only: region rendering, frozen ColPali embedding/MaxSim scoring and one-ROI selection. No Qwen, answers, evaluator, gold/evidence labels, quality analysis or final150 generation.

## 6. Exact Technical Cohort

20 unique samples in the exact frozen R4.0/R4.0B order, spanning 15 documents.

## 7. Final150 Overlap Audit

Sample overlap 0; document overlap 0.

## 8. Persisted C3 Identity

C1/C2/C3 are exact persisted P1/P2/P3. All page paths and hashes passed; no retrieval rerun occurred.

## 9. Frozen ROI Policy

288 DPI direct PDF render, 3×3 overlapping half-page regions, nine/page, 27/query, one ROI.

## 10. Policy/Code SHA

Policy SHA-256 `adfc10d48f900672b1edc1bc2120bc8932f21bdd3121216ea340ffdee8418c1f`; implementation SHA-256 `6eabf18b5134874a9126bb26ac0e496d664163ef8f524c6db63480268cad699f`; policy-lock commit `0a521fee8549a217371a0ddcedf08a75b8abde26`.

## 11. Region Rendering

58 unique pages and 522 logical regions.

## 12. Crop Integrity

520 unique crop hashes; reused 0; R5.0P-owned 522; all paths/hashes passed.

## 13. ColPali Configuration

Backbone `30ab955d073de4a91dc5a288e8c97226647e3e5a`; adapter `6e6cf48566f6fbb8eb429a4bf90f39006d703317`; query-conditioned multi-vector MaxSim.

## 14. Embedding Reuse/New Generation

Reused 2; new 518; owned-existing 0.

## 15. Embedding SHA Inventory

520 embeddings, 137975240 bytes, per-file SHA complete.

## 16. Candidate Scoring

Expected and actual: 540 rows; 27 candidates for each of 20 samples.

## 17. Tie-Break Behavior

Score descending, C3 rank ascending, region index ascending; exact top-score ties: 3.

## 18. One-ROI Selection

20/20 samples have exactly one selected ROI.

## 19. ROI Source-Rank Distribution

{'C1': 8, 'C2': 8, 'C3': 4}.

## 20. Region-Index Distribution

{'0': 2, '1': 5, '2': 1, '3': 1, '4': 3, '5': 3, '6': 2, '7': 2, '8': 1}.

## 21. Cache/Storage Accounting

Embedding cache for this cohort: 137975240 bytes. Crop and embedding artifacts are R5.0P-owned unless exact-compatible reuse is recorded.

## 22. Raw Selection Lock

Commit `d2df0920ed4050f0cd40f439083b4cdf59c752fb`; raw-lock SHA-256 `9ef259e1b5d78eac0021bfff178cc692b8815fd9e9456b81296afbf2ebde292e`; all locked artifact hashes passed.

## 23. Integrity Gate

PASS across all 69 acceptance checks.

## 24. Deviations

None.

## 25. Exact Decision

`R5_0P_PREPARATION_PASS`

## 26. Recommended Next Milestone

`R5.0R_SINGLE_ROI_TECHNICAL_LIFECYCLE_GATE`; do not run automatically.

## 27. STOP Confirmation

No Qwen reader inference, answer generation, final150 generation, evaluator, ACC/F1, correctness inspection, retrieval rerun, policy tuning, OCR, new model, agent, router, second ROI, deployment change or paper modification occurred.
