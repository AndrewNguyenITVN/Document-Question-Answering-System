# R5.0 — Single-ROI Technical Gate Report

## 1. Status

`R5_0_TECH_POPULATION_UNAVAILABLE`

## 2. Scope

Technical-only, non-final150, no correctness or quality analysis.

## 3. Provenance

R1, R2, R3B-A tags and the locked R3C/R4 states passed verification.

## 4. R5-PRE Decision

`DESIGN_REVIEW_COMPLETE — GO_R5_WITH_TECHNICAL_GATE_FIRST`; SHA-256 `9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457`.

## 5. ROI Artifact Integrity

PASS for the frozen 150 preparation: 150 aligned C3 inputs, 150 exactly-one selections, all page/crop hashes verified. These final150 artifacts were not used for technical generation.

## 6. Embedding Inventory Snapshot

3537 existing `.pt` files, 938496969 bytes. Snapshot SHA-256 `b70bcf2796892dd33bad8e229c1f2f4d5564b8f2fa4d922a82481f5e85d74be6`. Snapshotting was read-only and did not affect selection.

## 7. Technical Population

The preferred frozen R4 cohort contains 20 unique validation samples with zero final150 sample and document overlap. It has 0 existing R3C single-ROI selections. No alternative already-selected non-final cohort exists. Creating selections is forbidden, so usable `n=0`.

## 8. Exact Qwen Config

Qwen3-VL-8B revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4 double quantization, BF16 compute, SDPA, batch 1, processor pixels 200704–401408, deterministic decoding, 64-token maximum. Qwen was not loaded.

## 9. Answer Prompt / ROI Provenance Label

Frozen R1 semantic prompt SHA-256 `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`. ROI label SHA-256 `860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9`.

## 10. Input Order

Frozen contract: C1 full page, C2 full page, C3 full page, one selected ROI.

## 11. Completion

0/20; not run because the technical population is unavailable.

## 12. Output-Token Distribution

Not measured; zero Qwen calls.

## 13. Token-Ceiling Analysis

Not measured; zero Qwen calls.

## 14. Repetition / Blank / Incomplete

Not measured; zero Qwen calls.

## 15. Latency

Not measured.

## 16. CUDA

Not measured; Qwen was not loaded.

## 17. CPU RSS

Not measured.

## 18. OOM / Offload

No execution; 0 observed OOM and no offload process was initiated.

## 19. Frozen Resource Comparison

R1 C3: mean 2121.78 ms, P95 3235.31 ms, peak allocated 6911.63 MiB. R1 C4: 2782.98 ms, 4059.56 ms, 7334.65 MiB. R3B-A two ROI: 2732.01 ms, 5031.81 ms, 9810.92 MiB. R4.1A C5: 3642.46 ms, 5481.11 ms, 7841.95 MiB. R5.0 deltas are unavailable because no technical run occurred.

## 20. Scientific-Feasibility Gate

NOT EVALUATED; FAIL-CLOSED for population unavailability.

## 21. Deployment Gate

NOT EVALUATED.

## 22. Deviations

None. Stopping is the exact protocol-prescribed behavior.

## 23. Exact Technical Decision

`R5_0_TECH_POPULATION_UNAVAILABLE`

## 24. Recommended Next Milestone

`STOP_QUALITY_OPTIMIZATION`; move to system validation, deployment work, thesis writing and limitations only after human direction.

## 25. STOP Confirmation

No final150 generation, evaluator, quality analysis, retrieval, embedding computation, MaxSim computation, ROI reselection, C5, screening, clues, OCR, model addition, agent, router, second ROI or deployment modification occurred.
