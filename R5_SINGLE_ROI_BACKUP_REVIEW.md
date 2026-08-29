# R5-PRE — C3 Single-ROI Backup Feasibility and Scientific Design Review

## 1. Status

`DESIGN_REVIEW_COMPLETE — GO_R5_WITH_TECHNICAL_GATE_FIRST`

This is a read-only pre-experiment review. It is not a scientific result and does not authorize R5.0 or final150 execution automatically.

## 2. Provenance

| Milestone | Verified locked state |
|---|---|
| R1 | Tag `r1-qwen3-vl-8b-reader-upgrade-v1` resolves to `5dca621257953594785d9cb70ad8a72a620086bf`; frozen C3 ACC 30.3292%, F1 37.2900%; safe rollback is ColPali C3 + Qwen3-VL-8B NF4. |
| R2 | Tag `r2-qwen3-oracle-decomposition-v1` resolves to `f7e28bc0b50b96d94050ac696d5bc03690ae9ea9`. |
| R3B-A | Tag `r3b-a-locked-auto-roi-evaluation-v1` resolves to `b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2`; decision `AUTO_ROI_WEAK_SIGNAL`. |
| R3C | `FAIL_CLOSED_BEFORE_FINAL150`; `SHOOTOUT_INCOMPLETE`; 0 final150 generation calls and 0 evaluator calls. |
| R4.1A | `DIRECT_C5_WEAK_OR_MIXED`; `DIRECT_C5_NOT_SUPPORTED`. |
| R4.0B | Branch `r4-0b-page-selection-only-gate`, commit `ef30936bcc3522e077676f7f19e69892ed9afc5c`; decision `R4_0B_FAIL_FORMAT`; technical-lock file SHA-256 `4af8482ec45d84740131d6879263e737e947a2a50fb96275b8128cb525cf38ee`; Stage B and R4.1B were not run. |

The pre-existing untracked `paper/` directory was not modified.

## 3. Motivation

The review question is whether frozen real C3 plus exactly one frozen query-conditioned high-resolution ROI is the most justified remaining minimal quality experiment. It preserves one retriever, one reader, and one Qwen call per query. Direct C5 did not pass the practical gate, while the two-stage context-screening line failed frozen technical gates. ROI therefore remains a mechanism-motivated backup, not an assumed improvement.

## 4. R3B-A Evidence

R3B-A compared audited gold pages against the same gold pages plus **two** AUTO-ROI images. It did not test real C3 plus one ROI.

| Measure | Gold-page baseline | Gold + 2 ROI | Delta |
|---|---:|---:|---:|
| ACC | 35.9551% | 39.2884% | +3.3333 pp |
| F1 | 39.9501% | 43.3328% | +3.3827 pp |

Paired 95% CIs crossed zero: ACC `[-2.6667, +9.3333] pp`, F1 `[-3.1137, +10.0680] pp`. Document-cluster 95% CIs also crossed zero: ACC `[-2.8986, +9.8684] pp`, F1 `[-3.9669, +10.8909] pp`. McNemar counted 13 rescues and 8 regressions (`p=0.3833`). Thus the point estimate is positive but uncertain, is not production validation, does not show that one ROI reproduces the two-ROI gain, and does not show that ROI helps universally.

Descriptive deltas were: single-page `+2.30 ACC / +3.12 F1 pp`; cross-page `+4.76 / +4.30`; text/layout `+1.41 / +2.25`; table `+10.81 / +11.62`; chart/figure `+0.00 / -0.65`. Categories overlap, subgroup tests were not inferential, and the table signal must not be converted into a router.

Two-ROI generation telemetry was mean 2732.01 ms, median 2422.73 ms, P95 5031.81 ms, peak CUDA allocated 9810.92 MiB, reserved 10002 MiB, 0 OOM, 0 offload, and 150 Qwen calls.

## 5. R3C Artifact Readiness

| Artifact class | Status | Static verification |
|---|---|---|
| Persisted real-C3 sample IDs/order | COMPLETE | 150/150 selected rows align with the frozen R1 C3 raw population and order. |
| Exact three C3 page IDs/order/query | COMPLETE | All 150 page lists and question hashes match frozen R1; selected source rank agrees with C3 order. |
| Persisted C3 pages | COMPLETE | 329 unique `(doc_id,page_idx)` rows; all page images and PDFs exist and match stored SHA-256 values. |
| Deterministic region geometry | COMPLETE | 288 DPI, nine half-page overlapping regions per page, indices 0–8 and nine coordinate boxes. |
| Region-image hashes | COMPLETE | 2961 logical positions, 2938 unique crop SHA-256 values; every logical crop path exists and matches its stored content hash. |
| Region embedding hashes | PARTIAL | All 2938 hash-keyed embedding files exist with counts and byte sizes consistent with the manifest, and the entry inventory has a canonical SHA-256. The historical manifest did not store an independent content SHA-256 for every `.pt` file. This is a provenance caveat, not a future reader-input gap, because R5 consumes the locked selected crop images rather than rerunning selection. |
| Cache manifest | COMPLETE | Status `LOCKED_BEFORE_FINAL150`; model revisions, MaxSim policy, counts, sizes, manifest SHA values and selection SHA are present. |
| Selected ROI/query | COMPLETE | 150 unique samples, exactly one selection each, with source page, C3 rank, region index, crop path/hash, MaxSim score and tie-break. |

Overall R5 inference-input readiness is **COMPLETE**. Before R5.0, preregistration should snapshot the current embedding inventory/content hashes for provenance completeness, while treating the already locked selection manifest and verified crop hashes as the authoritative inference inputs. It must not recompute selection.

## 6. R4 Context-Research Outcomes

R4.1A direct C5 changed C3 `30.3292 / 37.2900` to C5 `30.9831 / 36.4507`: `+0.6539 ACC / -0.8393 F1 pp`, so `DIRECT_C5_NOT_SUPPORTED`.

R4.0 clue-based screening completed 20 technical screen calls but only 4/20 parsed validly; screen mean was 7932.45 ms and P95 10059.95 ms. R4.0B page-only selection reduced screen mean to 3675.97 ms and P95 to 3984.95 ms, but reached only 19/20 parser validity and therefore failed the frozen 20/20 gate. This does not scientifically disprove page selection: Stage B and R4.1B were never run. It means further automatic prompt revision is not justified under the frozen protocol.

## 7. Exact Frozen ROI Policy

- Source pages are only frozen C1, C2 and C3.
- Each source PDF page is rendered directly with PyMuPDF `fitz.Matrix(4,4)`, `alpha=False`, effectively 288 DPI.
- Each page is divided into a 3×3 overlapping grid. Every crop is half the page width and height; horizontal and vertical starts are at 0%, 50% and 100% of the available travel.
- There are exactly nine candidates per page and 27 candidates per query.
- The frozen ColPali backbone/adapter score every candidate using query-conditioned multi-vector MaxSim.
- Sort order is MaxSim descending, C3 page rank ascending, region index ascending.
- Exactly the top one ROI is selected per query.
- C1, C2 and C3 remain full-page reader inputs; the ROI supplements its source page and never replaces it.

No policy alteration, adaptive count, router, OCR, new geometry or recomputation is recommended.

## 8. Real-C3 Single-ROI Availability

`REAL_C3_SINGLE_ROI_QA_MISSING`

No final150 artifact contains real persisted C3 plus exactly one selected ROI plus a Qwen3 final answer. R3B-A used gold pages plus two ROI; R3C stopped after preparation and an Arm B technical-gate failure. Scientific quality is unknown.

## 9. Remaining Directions

| Candidate | Quality upside | Evidence | VRAM risk | Latency | Complexity | Thesis fit | Status |
|---|---|---|---|---|---|---|---|
| A. Frozen C3 | LOW | HIGH | LOW | LOW | LOW | MEDIUM | BASELINE |
| B. Real C3 + exactly 1 ROI | MEDIUM | MEDIUM | MEDIUM | MEDIUM | LOW | HIGH | ACTIVE_CANDIDATE |
| C. Direct C5 | LOW | HIGH | LOW | MEDIUM | LOW | MEDIUM | REJECTED |
| D. Page-selection refinement | MEDIUM | LOW | MEDIUM | HIGH | MEDIUM | MEDIUM | DEFERRED |
| E. One-call evidence prompt | LOW | LOW | LOW | MEDIUM | LOW | MEDIUM | REJECTED |
| F. Full SLEUTH/MARDoc/DocAgent/MACT | HIGH | LOW | HIGH | HIGH | HIGH | LOW | REJECTED |
| G. Larger model | HIGH | LOW | HIGH | HIGH | MEDIUM | LOW | REJECTED |
| H. OCR | MEDIUM | LOW | MEDIUM | HIGH | HIGH | MEDIUM | REJECTED |
| I. LoRA/fine-tuning | MEDIUM | LOW | HIGH | HIGH | HIGH | MEDIUM | DEFERRED |

Single ROI is the best remaining active candidate because it has some frozen mechanism evidence, prepared inputs, a one-call design and substantially less architectural expansion than the alternatives.

## 10. Scientific Hypothesis

> Adding one query-conditioned high-resolution region to the frozen real-C3 multimodal context may improve evidence localization and fine-detail readability without increasing the page-retrieval budget or introducing a second Qwen call.

- Scientific plausibility: **MEDIUM** — positive R3B-A point estimates and a strong table subgroup motivate the mechanism, but the tested pages/count differ and CIs cross zero.
- Engineering plausibility: **HIGH** — the cache and one-ROI selection are ready, the existing processor supports a fourth image, and a heavier two-ROI configuration completed without OOM/offload.
- Expected quality upside: **MEDIUM** — a practically meaningful gain is possible but transfer is uncertain.
- Expected complexity: **LOW** — one offline selection artifact, one extra image and still one Qwen call; operational cache management remains.
- Thesis value: **HIGH** — success would isolate visual localization at fixed retrieval breadth and fixed reader-call count; a disciplined negative result also closes the remaining minimal direction.

## 11. Why One ROI

`ONE_ROI_JUSTIFIED`

This is a minimality judgment, not a quality claim. R3B-A used two ROI but approached 9.81 GiB allocator peak. One ROI is the smallest prepared intervention that tests localization while limiting duplicated evidence, visual tokens and resource cost. There is no evidence that two ROI are required, and there is no evidence yet that one will reproduce the two-ROI gain.

## 12. Input Composition

The existing Qwen processor and R3A reader can express four ordered images, and the R3C generation code can load the selected crop directly:

`C1 full page → C2 full page → C3 full page → selected full-resolution ROI → one Qwen answer call`

The semantic answer instruction should remain the exact frozen R1 instruction. A small technical label before the fourth image is necessary to preserve provenance and prevent Qwen from treating it as an independent retrieved page: `Supplementary high-resolution crop from retrieved page rank C#:`. That label and its SHA must be frozen before R5.0. The abandoned R3C Arm A instruction explicitly mentioned automatic ROI and therefore is not semantically identical to R1; it should not be adopted silently. No implementation is performed here.

## 13. Resource Feasibility

Verified historical telemetry:

| Configuration | Mean | P95 | Peak CUDA allocated | OOM/offload |
|---|---:|---:|---:|---|
| R1 C3 | 2121.78 ms | 3235.31 ms | 6911.63 MiB | 0 / false |
| R1 C4 | 2782.98 ms | 4059.56 ms | 7334.65 MiB | 0 / false |
| R3B-A gold + 2 ROI | 2732.01 ms | 5031.81 ms | 9810.92 MiB | 0 / false |
| R4.1A C5 | 3642.46 ms | 5481.11 ms | 7841.95 MiB | 0 / false |

No interpolation is claimed. These observations make C3 plus one ROI likely feasible on the tested RTX 3060 12 GB, but no artifact tested the exact configuration and lifecycle. `TECHNICAL_RISK_LOW` for basic execution, with exact latency/VRAM still requiring measurement.

## 14. Need for R5.0

**YES.** R3C's technical code would have tested Arm A only after Arm B passed, but Arm B failed first; no `r3c_arm_a_feasibility.json` exists in the repository or history. Therefore no existing artifact exactly covers real C3 + one ROI + frozen Qwen3 in the same process lifecycle.

## 15. Proposed R5.0 Gate

Use the same fixed 20 non-final validation samples where possible. Load frozen C1/C2/C3 and each already-selected ROI, make exactly one Qwen call/query, perform no correctness scoring, and record completion, generated tokens, blank/incomplete outputs, repetition, latency, CUDA allocated/reserved, CPU RSS, OOM and offload.

Frozen scientific-feasibility thresholds recommended for human approval:

- 20/20 complete; exactly 20 Qwen calls and 1/query.
- 0 OOM; 0 CPU offload; 0 blank/incomplete outputs; 0 pathological repetition.
- Token-ceiling hits at 64 tokens: at most 1/20, and the hit must still be a syntactically complete answer. This distinguishes an isolated long answer from systematic truncation.
- Peak CUDA allocated `< 10,000 MiB`.
- Mean generation latency `<= 3,500 ms`; P95 `<= 5,500 ms`.

These ceilings sit above R1 C4 and around the heavier R3B-A P95 while preserving headroom below the 12 GB card. They are feasibility thresholds, not promised estimates.

Deployment acceptability should be reported separately, not used to erase scientific findings: target peak `< 9,000 MiB`, mean `<= 3,000 ms`, P95 `<= 5,000 ms`, with all reliability rules unchanged. Failing only these stricter deployment targets means scientifically runnable but not yet deployment-preferred.

## 16. Proposed Scientific Experiment

- B0: reuse frozen existing real-C3 Qwen3 results; do not rerun.
- A: exact same persisted C1/C2/C3 plus exactly one frozen selected ROI, same Qwen3 revision/config, one call.
- Population/order: exact final150.
- Run only Arm A after R5.0 and preregistration pass.
- Label the experiment `EXPLORATORY`, `REUSED_FINAL150`, `NOT_INDEPENDENT_CONFIRMATION`.
- Do not rerun C3, C5 or R3B-A; do not add another arm.

## 17. Preregistration Requirements

Freeze before any final150 generation: exact population/order; C3 page IDs/order and image hashes; selected ROI/sample with source rank, region index, crop path and hash; cache manifest plus a static current embedding inventory/content-hash snapshot; ROI policy code/config SHA; Qwen repository/revision/config and NF4 parameters; processor/chat-template SHA; exact answer prompt and technical-label SHA; image order; `max_new_tokens=64`; deterministic decoding; evaluator/extraction configuration; ACC/F1 definitions; paired and document-cluster bootstrap seeds/draws; clustering key; McNemar; subgroups; telemetry; practical and engineering gates; missing/failure handling. No score-driven tuning is permitted.

## 18. Primary Comparison

Primary comparison: `(real C3 + 1 ROI) − frozen real C3` on the same 150 samples. Report ACC and F1, paired bootstrap, document-cluster bootstrap, exact McNemar, and the four binary transitions. R3B-A is mechanism motivation only, not the primary comparator.

## 19. Subgroups

Predeclare descriptive single-page, cross-page, text/layout, table and chart/figure summaries. Also report ROI source rank C1/C2/C3 and region-index distribution descriptively. No subgroup pass/fail gate, table/chart router or adaptive ROI count is allowed.

## 20. Quality Gate

Keep the established practical gate:

- Delta ACC `>= 0.00 pp`.
- Delta F1 `>= +3.00 pp`.
- Rescues `>` regressions.

This balances non-regression with a thesis-relevant effect size and paired stability; statistical intervals affect strength classification rather than forcing a binary practical rejection.

## 21. Engineering Gate

- Exactly 1 Qwen call/query and 150 total.
- 150/150 completed; 0 OOM; 0 CPU offload; 0 blank/incomplete outputs; 0 pathological repetition.
- At most 1/150 token-ceiling hit, and it must still be a complete answer; otherwise fail for systematic truncation.
- Peak CUDA allocated `< 10,000 MiB`.
- Mean generation latency `<= 3,500 ms`; P95 `<= 5,500 ms`.
- No OCR, new model, agent, router, additional ROI or retrieval recomputation.

The separate deployment targets remain peak `< 9,000 MiB`, mean `<= 3,000 ms`, P95 `<= 5,000 ms`.

## 22. Strength Labels

- `SINGLE_ROI_STRONG_UPGRADE`: practical and engineering gates pass, and both paired-F1 and document-cluster-F1 95% CI lower bounds are greater than zero.
- `SINGLE_ROI_PROMISING_UPGRADE`: practical and engineering gates pass, but both interval conditions above are not satisfied.
- `SINGLE_ROI_ENGINEERING_REJECTED`: practical quality gate passes but engineering gate fails.
- `SINGLE_ROI_NOT_SUPPORTED`: practical quality gate fails, regardless of isolated subgroup gains.

## 23. Stop Rule

`STOP_RULE_RECOMMENDED`

If one ROI fails the practical quality gate, stop new quality-optimization experiments within the current thesis/RTX 3060 scope. Do not automatically escalate to more ROI, adaptive ROI, C4/C5+ROI, screening combinations, OCR, agents, a larger model or LoRA. Move to full-system validation, deployment, thesis writing, and limitations/future work. If one ROI passes, retain it as the sole minimal-upgrade candidate; do not combine treatments automatically.

## 24. Thesis Value

Success has **HIGH** thesis value: it would support the claim that query-conditioned high-resolution localization can improve fixed top-3 multimodal RAG without broader page retrieval or another reader call.

A failure still has **HIGH capstone value** within this exploratory sequence: it would show that the gold-page/two-ROI weak signal did not transfer to a minimal real-retrieval setting, alongside negative/mixed page-breadth results and technically brittle screening. The defensible conclusion would be that frozen C3 remains the best observed quality-cost configuration under this hardware and reused-final150 scope, not that ROI can never work.

## 25. Risks

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| R1. Gold-page/two-ROI signal may not transfer to real C3/one ROI | HIGH | HIGH | Same-population paired comparison against frozen C3; describe R3B-A only as motivation. |
| R2. One ROI may be weaker than two | MEDIUM | MEDIUM | Treat one ROI as a minimality test; freeze the stop rule and do not escalate post hoc. |
| R3. Duplicate full page and crop may anchor incorrectly | MEDIUM | HIGH | Preserve source-rank label; report rescue/regression and source-rank diagnostics. |
| R4. ROI may help tables but harm charts | MEDIUM | HIGH | Predeclare both descriptive subgroups; retain aggregate gate; no router. |
| R5. VRAM/latency may rise without aggregate gain | MEDIUM | HIGH | Mandatory R5.0 and frozen engineering thresholds. |
| R6. final150 has been repeatedly exposed | HIGH | HIGH | Mark exploratory/reused/not independent; make no confirmatory claim. |
| R7. Selection follows earlier salvage analysis | HIGH | MEDIUM | Freeze all artifacts before scores; disclose design-selection history and prohibit tuning. |
| R8. Cache may drift | LOW | CRITICAL | Verify selected crop hashes and inventories before R5.0; snapshot embedding byte hashes without recomputation. |
| R9. Selected ROI may come from an irrelevant retrieved page | MEDIUM | HIGH | Report source rank and paired failures; interpret as an end-to-end retrieval-conditioned treatment. |
| R10. Small subgroups may invite post-hoc routing claims | HIGH | MEDIUM | Descriptive-only labels; no subgroup gates, routing or adaptive policy. |

## 26. Final Recommendation

`GO_R5_WITH_TECHNICAL_GATE_FIRST`

The selected reader inputs are complete and hash-verifiable, the remaining mechanism is scientifically plausible, and the candidate is minimal. The exact process lifecycle has not been tested, so R5.0 is mandatory. Passing R5.0 authorizes only a separately preregistered future Arm A run; it does not itself authorize final150 automatically.

## 27. STOP Confirmation

- No final150 scientific generation, evaluator call, ACC/F1 analysis, or deployment modification was performed during R5-PRE.
- R5-PRE did not rerun retrieval, recompute ROI selection, change the ROI policy, or modify any historical result.
- R4.0B remains locked as `R4_0B_FAIL_FORMAT`; Stage B and R4.1B were not run.
- R1 remains the safe rollback: ColPali C3 + Qwen3-VL-8B NF4.
- No R5.0, final150, scientific lock/tag, deployment change, OCR, model addition, agent or router was run or created.
