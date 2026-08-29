# Qwen3 R3A automated bottleneck intervention — fail-closed report

## Scientific status

R3A is **FAIL-CLOSED / INCOMPLETE**. No main scientific result, decision gate,
or final tag exists. R3.0 human review remained aborted before annotation; no
human labels were fabricated.

## Provenance and frozen baseline

- R2 tag target: `f7e28bc0b50b96d94050ac696d5bc03690ae9ea9`.
- R2 main lock SHA-256: `998521f4b30bcf64bf8bda2a462a108b2433422dd745e513e2f05816761e99d6`.
- Population: exact final150, 30 PDFs, exact audited gold pages.
- Frozen R2 Qwen3 gold-page Oracle was reused and not rerun.

## Arm A — automatic high-resolution ROI

Arm A completed 150/150. It used direct 288-DPI PDF renders, nine fixed
overlapping half-page tiles per audited page, frozen ColPali MaxSim ranking,
and at most two query-conditioned ROI crops. Full gold pages were retained.
The 1/3/4/5/6 full-page plus two-ROI feasibility gate passed without OOM or
CPU offload. Raw predictions were locked before any evaluator call:

- raw SHA-256: `b53351a7085d1eeb69a2be2aee724e5a1c1cee4a23f03052bdfb4f348f076bb7`;
- raw-lock SHA-256: `91d618b19a84d7055ce9b5bad70acc945ed8420b3b4cc6d2a3c9cee4697fcc75`.

Arm A was not evaluated because the cross-arm study failed before Arm B raw
completion. Therefore this report makes no ACC/F1 or improvement claim.

## Arm B — structured evidence reasoning

The initial 96-token evidence budget and a user-authorized 192-token amendment
both truncated a long JSON evidence list. A final, prompt-preserving 768-token
technical amendment was committed before restart. It completed 153 evidence
records, then failed at `mmlb-1088-252d5fb69c`, `page_idx=4`: deterministic
repetition exhausted the terminal budget and left JSON incomplete.

No JSON was repaired, no evidence was edited, and no incomplete record was
passed to synthesis. Arm B synthesis, raw prediction lock, GPT extraction,
official scoring, statistics, transition analysis, and decision gate were not
run.

## Deviations and acceptance

The post-preregistration Arm B budget amendments are material deviations even
though no evaluator score was inspected and the semantic prompt remained
unchanged. The terminal format failure makes original R3A acceptance
impossible. `R3A_MAIN_RESULTS_LOCK.json` and a final scientific tag were
intentionally not created.

## Reproducibility and rollback

Failure attempts, the incomplete terminal evidence stream, amendments, and
their SHA-256 values are preserved in `outputs/R3A_FAILURE_EVIDENCE_LOCK.json`.
R1 remains the safe rollback system: ColPali C3 + Qwen3-VL-8B NF4. R1, R2,
F1.x, PC4, BFULL, D1, BEAI, DocumentChatCore, deployment policy, and `paper/`
were not modified.

## STOP

The scientifically clean next action would require a new preregistered study
with bounded/deduplicated evidence output or constrained JSON generation. It
must not be retrofitted into this failed R3A run.
