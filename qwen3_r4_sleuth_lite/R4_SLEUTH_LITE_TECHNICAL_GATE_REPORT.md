# R4.0 — SLEUTH-Lite Technical Feasibility Gate Report

## 1. Scope

R4.0 was a technical-only, non-final150 gate. It tested output-format reliability, a same-process two-call Qwen lifecycle, hardware use, latency, and a direct-C5 technical control. It did not evaluate answer correctness and did not run an evaluator or any quality statistic.

**Technical decision:** `R4_TECH_GATE_FAIL_FORMAT`

R4.1 is not authorized by this result.

## 2. Provenance

- Branch: `r4-sleuth-lite-technical-gate`
- Starting HEAD and frozen R3C failure commit: `204b2f4dc11b45acc2dff3097eb799c89028cbfc`
- R1 tag/target: `r1-qwen3-vl-8b-reader-upgrade-v1` / `5dca621257953594785d9cb70ad8a72a620086bf`
- R2 tag/target: `r2-qwen3-oracle-decomposition-v1` / `f7e28bc0b50b96d94050ac696d5bc03690ae9ea9`
- R3B-A tag/target: `r3b-a-locked-auto-roi-evaluation-v1` / `b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2`
- R3C state: `FAIL_CLOSED_BEFORE_FINAL150`, `SHOOTOUT_INCOMPLETE`, 0 final150 generation calls, 0 evaluator calls, no scientific scores.
- R4-PRE SHA-256: `0349c26a40cbbf35dc976ff9f851615afed9cb11eb04e1e96c3de09cbd51b853`
- Persisted final150 C5 input SHA-256: `b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772`
- Persisted C5 audit: 150/150 samples and 468 unique images; no retrieval rerun.

Full provenance is frozen in `R4_ROLLBACK_POINT.json`.

## 3. R4-PRE decision

R4-PRE concluded `GO_R4_WITH_MODIFICATIONS`, requiring a direct Qwen3-C5 control, exactly two sequential calls for SLEUTH-Lite, selected full-page images plus bounded source-linked clues, and a technical gate before scientific generation.

## 4. Technical cohort

- Source: already-exposed validation150 population with persisted ColPali B1 full rankings and rendered page cache.
- Selection seed: `20260829`.
- Size: 20 unique samples.
- Exactly five persisted top-ranked page images per sample in P1–P5 order.
- final150 overlap: 0 sample IDs and 0 document IDs.
- Category coverage: single-page 11, cross-page 9, table 4, chart/figure 9, text/layout 12. Categories overlap.
- Gold answers and gold page IDs are absent from the technical population artifact and were not used in decision logic.

## 5. Exact screen prompt and SHA

SHA-256: `b5434435babf4fe79b7f304d994f4c8360ce9761d668572aed985289801f03ff`

```text
You are screening five retrieved document pages for a question.

The pages are labeled P1 through P5 in retrieval order.

Select the one to three pages that are most useful for answering the
question.

Return only this format:

PAGES: <comma-separated page ranks>
MORE_THAN_3: <YES or NO>
CLUE 1 [P#]: <very short observable fact>
CLUE 2 [P#]: <very short observable fact>
CLUE 3 [P#]: <very short observable fact>

Rules:

- PAGES must contain 1 to 3 distinct ranks from P1,P2,P3,P4,P5.
- Include at most three clues.
- Every clue must cite one selected page.
- Each clue must describe directly visible evidence only.
- Keep each clue extremely concise.
- Do not answer the question.
- Do not explain your reasoning.
- Do not infer a value that is not visibly supported.
- If fewer clues are useful, omit unused clue lines.
- MORE_THAN_3 means relevant evidence appears to require more than
  three of the five candidate pages.

Question:
{question}
```

Generation was deterministic with `max_new_tokens=128`, `do_sample=false`, no JSON, no code fence, and no chain-of-thought request.

## 6. Parser contract

The parser tolerated case, whitespace, and blank-line differences. It required exactly one `PAGES` field with 1–3 distinct P1–P5 ranks, one `MORE_THAN_3` field with YES/NO, no more than three clues, and every clue rank in the selected set. It performed zero semantic repairs and rejected unrecognized nonblank lines.

Five parser tests passed before generation. The frozen parser was not changed after model outputs were observed.

## 7. Qwen configuration

- `Qwen/Qwen3-VL-8B-Instruct`
- Revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`
- bitsandbytes NF4, double quantization, BF16 compute
- SDPA, `device_map=auto`, batch size 1
- Processor `min_pixels=200704`, `max_pixels=401408`
- Screen: 128 generated-token maximum
- Final/direct answer: 64 generated-token maximum
- Deterministic generation, local files only
- RTX 3060 12 GB

No OCR, second model, CPU offload, reflection, reviewer, or iterative agent loop was introduced.

## 8. Same-process lifecycle

Qwen3 was loaded once. Each screen call was followed by CUDA synchronization, telemetry capture, deletion of temporary input/output tensors, Python garbage collection, and CUDA cache cleanup. The model was not unloaded. A final call was made only after a successful semantic parse. Direct C5 was then run as a distinct one-call phase with per-call peak counters reset.

Because 16 screens failed the mandatory contract, those cases correctly stopped after call 1. Only 4/20 reached call 2. Consequently, the observed end-to-end distribution is a fail-closed execution distribution, not an estimate of a complete two-call deployment lifecycle.

## 9. Screen completion

- Screen calls complete: 20/20
- Nonblank outputs: 20/20
- Parser-valid outputs: 4/20
- Token-ceiling hits: 0
- Pathological repetition: 0

## 10. Page-selection validity

All 20 outputs contained a syntactically valid `PAGES` selection with no invalid or duplicate ranks. Across all outputs:

- 1 page: 10
- 2 pages: 6
- 3 pages: 4

Among the four fully valid outputs: one selected 1 page and three selected 3 pages.

## 11. Clue validity

No clue cited an invalid or unselected rank. Across all outputs:

- 0 clues: 0
- 1 clue: 1
- 2 clues: 4
- 3 clues: 15

All four fully valid outputs contained three clues.

`MORE_THAN_3` distribution:

- YES: 0
- NO: 4
- missing: 16

The single exact failure mode was omission of the required `MORE_THAN_3` line in 16/20 outputs. No automatic repair was applied.

## 12. Screen output-token distribution

- Minimum: 29
- Median: 58.5
- Maximum: 89
- Ceiling hits at 128: 0

The format failure was therefore not caused by the generation-token ceiling.

## 13. Final output completion

- Complete final calls: 4/20
- Token-ceiling hits: 0
- Blank/incomplete: 0
- Repetition anomalies: 0

The other 16 final calls were intentionally not made because their screen outputs failed semantic parsing. No technical output was inspected for correctness.

## 14. Direct-C5 technical control

- Complete: 20/20
- Calls/query: 1
- Token-ceiling hits: 0
- Blank/incomplete: 0
- Repetition anomalies: 0
- OOM: 0
- CPU offload: 0
- Technical gate: PASS

Direct Qwen3 C5 is technically executable under the frozen five-image configuration.

## 15. Screen latency

| n | Mean | Median | P95 | Max |
|---:|---:|---:|---:|---:|
| 20 | 7.932 s | 7.759 s | 10.060 s | 10.343 s |

The mean exceeds both the 5.0-second scientific ceiling and the 4.0-second deployment target.

## 16. Final latency

| n | Mean | Median | P95 | Max |
|---:|---:|---:|---:|---:|
| 4 | 1.661 s | 1.844 s | 1.954 s | 1.969 s |

This is a four-case conditional measurement only because format failures prevented the remaining calls.

## 17. End-to-end latency

| n | Mean | Median | P95 | Max |
|---:|---:|---:|---:|---:|
| 20 | 8.536 s | 7.988 s | 11.442 s | 11.673 s |

These values mix 16 one-call fail-closed cases with four complete two-call cases and therefore understate the intended always-two-call lifecycle. They are reported for execution accounting, not deployment projection.

## 18. Direct-C5 latency

| n | Mean | Median | P95 | Max |
|---:|---:|---:|---:|---:|
| 20 | 3.458 s | 3.299 s | 4.962 s | 4.962 s |

## 19. CUDA allocated/reserved

| Phase | Peak allocated | Peak reserved |
|---|---:|---:|
| Screen | 8045.61 MiB | 8286.00 MiB |
| Conditional final (n=4) | 6923.00 MiB | 6992.00 MiB |
| Two-call lifecycle observed maximum | 8045.61 MiB | 8286.00 MiB |
| Direct C5 | 7761.16 MiB | 7912.00 MiB |

Allocated memory remained below the 10.5 GiB scientific limit and the 10.0 GiB deployment target. Reserved memory is allocator telemetry and is not treated as physical dedicated VRAM use.

## 20. CPU RSS

Maximum sampled process RSS during the SLEUTH-Lite phase was 1669.05 MiB.

## 21. OOM and offload

- SLEUTH screen/final OOM: 0
- Direct C5 OOM: 0
- CPU/disk offload: false
- Model parameters remained on CUDA according to the recorded device map.

Hardware feasibility passed.

## 22. Scientific-feasibility gate

**FAIL**

| Component | Result | Reason |
|---|---|---|
| Completeness/format | FAIL | Parser 4/20; final 4/20; exactly two calls only 4/20. |
| Hardware | PASS | No OOM/offload; peak allocated 8045.61 MiB. |
| Scientific latency | FAIL | Mean screen 7.932 s > 5.0 s. |
| Direct C5 technical control | PASS | 20/20 complete with no truncation/OOM/offload/repetition. |

The decision label follows the specified priority: the mandatory screen-format contract failed, so the exact decision is `R4_TECH_GATE_FAIL_FORMAT`. The independent latency failure is also reported and must not be hidden.

## 23. Deployment target

**FAIL**

VRAM passed the stricter target, but mean screen latency exceeded 4.0 seconds and a valid always-two-call lifecycle was not completed on 20/20 cases. R4 cannot currently be described as an always-on deployment-feasible path.

## 24. Deviations

No protocol deviation occurred. No prompt, parser, token budget, model, page count, or quantization setting was changed after the first Qwen call. No automatic tuning or semantic repair was performed.

## 25. Exact technical decision

`R4_TECH_GATE_FAIL_FORMAT`

## 26. Recommended next milestone

Do not run R4.1.

The only recommended future pre-scientific revision is:

**R4.0b — ONE-SHOT SCREEN CONTRACT REVISION GATE**

Replace the two independent required header lines with one atomic first line:

```text
SELECT: P1,P3 | MORE_THAN_3: NO
```

Keep the existing clue cap, model, five images, 128-token budget, cohort rules, and all hardware/latency gates unchanged. This directly targets the only observed format defect—the model omitted the standalone `MORE_THAN_3` line in 16/20 cases. It must be separately approved and rerun only on non-final150 data. No second revision or automatic retry is recommended.

Even if the revised format passes, the measured screen latency must still pass the original scientific threshold before R4.1 can proceed.

## 27. STOP confirmation

- No final150 scientific generation or evaluator call occurred in R4.0.
- No ACC, F1, bootstrap, McNemar, rescue/regression, or correctness analysis was performed.
- R4.0 used the same Qwen3-VL-8B NF4 reader and did not introduce OCR, a new model, or an iterative agent loop.
- R1/R2/R3A/R3B-A/R3C and deployment artifacts remain unchanged.
- No scientific lock or scientific-result tag was created.
- R4.1 was not run.

STOP.
