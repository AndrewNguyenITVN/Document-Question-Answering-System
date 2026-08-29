# R4.0B Page-Selection-Only Gate Report

## 1. Status

Technical plus non-final evidence-retention diagnostic. Stage A failed format; Stage B was not authorized.

## 2. Motivation from locked R4.1A

Direct C5 showed mixed aggregate quality, while descriptive conditioned analysis suggested that additional C5 pages were useful when they contributed audited evidence and harmful when they did not. R4.0B therefore tests whether bounded query-conditioned page selection can preserve useful C5 evidence while pruning unnecessary context. This is not causal proof of context dilution.

## 3. Provenance

R4.1A tag/target and main-lock SHA passed. R1/R2/R3B-A/R3C/R4.0 histories passed and were not recomputed.

## 4. Scope

No final150 call, evaluator, answer scoring, ACC/F1, retrieval rerun, ROI, clues, MORE_THAN_3, OCR, new model, or agent.

## 5. C3/C5 identity verification

PASS. Persisted C3 equals C5 P1,P2,P3 sample-wise; mismatches: 0.

## 6. Exact Qwen config

Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`; NF4 double quantization; BF16 compute; SDPA; 200704-401408 pixels; deterministic.

## 7. Exact SELECT prompt + SHA

Prompt SHA: `e58542e19e5650e2d335b0bba98a31453da99f76a564221216a713470ee1cdc4`; max_new_tokens=16.

## 8. Parser contract

Exactly one SELECT line; 1-3 distinct ranks P1..P5; no semantic repair.

## 9. Same 20-case R4.0 cohort

20 unique validation samples; exact R4.0 five-image inputs/order; zero final150 sample/document overlap.

## 10. Screen completion

20/20 complete; parser valid 19/20. Invalid: mmlb-0872-51317b4e4d => `SELECT: P1,P2,P3,P4`.

## 11. Selection distribution

Valid-only: 1 page=10, 2 pages=4, 3 pages=5, mean=1.7368. P1=11/19, P2=6/19, P3=4/19, P4=9/19, P5=3/19.

## 12. Final technical lifecycle

19/20 final calls complete; the parser-invalid case was fail-closed and received no final call. No correctness inspection.

## 13. Screen latency

Mean 3675.97 ms; median 3580.24; P95 3984.95; max 4121.16.

## 14. Final latency

Mean 1206.57 ms; median 1040.24; P95 1955.66; max 2435.96.

## 15. End-to-end latency

Mean 5078.42 ms; median 4798.80; P95 6011.35; max 6399.05.

## 16. R4.0 vs R4.0B screen-latency comparison

Frozen R4 mean/median/P95: 7932.45/7758.61/10059.95 ms. R4.0B deltas: -4256.48/-4178.37/-6075.00 ms. R4.0 was not rerun.

## 17. CUDA / CPU / OOM / offload

Lifecycle peak allocated 7921.49 MiB; reserved 8040.00 MiB; peak CPU RSS 1688.30 MiB; OOM 0; offload false.

## 18. Stage-A scientific-feasibility gate

FAIL: format 19/20. Hardware PASS and latency PASS do not override the all-requirements gate.

## 19. Deployment target

FAIL because scientific feasibility failed. All standalone resource/latency deployment thresholds passed.

## 20. Stage-B validation population

NOT AUTHORIZED.

## 21. Evidence-label audit

NOT PERFORMED; audited labels were not joined.

## 22. Hit@Selected

NOT AVAILABLE.

## 23. Recall@Selected

NOT AVAILABLE.

## 24. AllEvidenceRecall@Selected

NOT AVAILABLE.

## 25. Evidence rescues/regressions vs C3

NOT AVAILABLE.

## 26. C5-added-evidence subset

NOT AVAILABLE.

## 27. Added-evidence retention

NOT AVAILABLE.

## 28. P4/P5 selection analysis

Stage-A valid screens only: includes P4 or P5 10/19. No evidence labels were joined.

## 29. Stage-B retention gate

NOT AUTHORIZED, not evaluated.

## 30. Exact R4.0B decision

`R4_0B_FAIL_FORMAT`

## 31. Limitations

Non-final 20-case technical cohort; no QA quality measurement; strict exact-output parser; 19-case final latency is conditional on parser validity.

## 32. Deviations

None.

## 33. Reproducibility

Acceptance 60/60; parser/config tests and pip check PASS. Raw screen/final text and complete telemetry are persisted.

## 34. Recommended next milestone

`C3_SINGLE_ROI_BACKUP_REVIEW` (recommendation only; not executed).

## 35. STOP confirmation

Stopped after Stage-A format failure. No Stage B, R4.1B, final150, evaluator, deployment, or prompt revision was run.

STOP.