# R5.0R — Single-ROI Technical Lifecycle Report

## 1. Status

`R5_0R_TECH_PASS_DEPLOYMENT`

## 2. Scope

Technical-only, exact non-final R5.0P cohort, with no correctness or scientific-quality analysis.

## 3. Why R5.0R exists after R5.0/R5.0P

R5.0 remains locked as `R5_0_TECH_POPULATION_UNAVAILABLE`. R5.0R is a separate technical lifecycle gate enabled by the later frozen R5.0P non-final preparation.

## 4. Provenance

R1, R2, R3B-A, R3C, R4.1A, R4.0B, R5-PRE, R5.0 and R5.0P verification: `PASS`.

## 5. Frozen technical cohort

20 samples, 15 documents, zero final150 sample overlap and zero final150 document overlap, in exact R5.0P order.

## 6. Input-integrity verification

`PASS`; hash mismatch count 0.

## 7. Frozen ROI-selection verification

Exactly one frozen ROI per query. Source ranks: {'C1': 8, 'C2': 8, 'C3': 4}. No ColPali load, recomputation, MaxSim, or reselection.

## 8. Exact Qwen configuration

Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4 double quantization, BF16 compute, SDPA, batch 1, processor 200704–401408 pixels, deterministic 64-token generation.

## 9. Answer prompt SHA

`93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`

## 10. ROI-label SHA

`860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9`

## 11. Four-image input composition

C1 full page, C2 full page, C3 full page, then the frozen selected ROI.

## 12. Same-process lifecycle

1 model load, 20 generation calls, 1.0 call/query. CUDA synchronized immediately before and after timed generation.

## 13. Completion

20/20 rows completed.

## 14. Output-token distribution

Counts: [3, 2, 4, 2, 2, 4, 4, 4, 4, 2, 4, 2, 4, 4, 6, 30, 7, 2, 7, 9].

## 15. Token-ceiling analysis

0 hits; 0 complete and 0 incomplete.

## 16. Blank/incomplete/repetition analysis

Blank 0; incomplete 0; pathological repetition 0.

## 17. Latency

Mean 2674.68 ms; median 2558.47 ms; P95 3027.68 ms; max 4208.41 ms.

## 18. CUDA allocated/reserved

Maximum allocated 7273.10 MiB; maximum reserved 7378.00 MiB.

## 19. CPU RSS

Maximum 1588.17 MiB.

## 20. OOM/offload

OOM 0; CPU offload 0.

## 21. Historical resource comparison

Versus frozen C3: mean +552.90 ms, P95 -207.63 ms, peak allocated +361.47 MiB. Descriptive deltas versus C4, gold+2ROI and direct C5 are stored in the comparison artifact; no intrinsic speed claim is made.

## 22. Scientific-feasibility gate

`PASS`.

## 23. Deployment target

`PASS`.

## 24. Deviations

One post-generation finalizer-only repair removed a duplicated boolean from the 76-item acceptance mapping after its length assertion stopped finalization. No config, input, prompt, model, generation, prediction, telemetry, gate, or decision changed, and no Qwen call was rerun.

## 25. Exact decision

`R5_0R_TECH_PASS_DEPLOYMENT`

## 26. Recommended next milestone

`R5.1_SINGLE_ROI_SCIENTIFIC_EVALUATION`; it was not run automatically.

## 27. STOP confirmation

R5.0R stops here. No final150 generation, evaluator, ACC/F1, correctness analysis, bootstrap, McNemar, rescue/regression, subgroup-quality analysis, C5, screening, clues, OCR, another model, agent, router, or second ROI occurred.
