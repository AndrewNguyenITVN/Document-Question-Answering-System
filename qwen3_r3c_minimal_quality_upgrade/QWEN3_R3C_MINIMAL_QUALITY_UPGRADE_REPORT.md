# Qwen3 R3C minimal quality upgrade shootout — fail-closed status

## Scientific status

R3C stopped at the pre-scientific Arm B technical format gate. No final150 scientific generation, evaluator call, ACC/F1 analysis, winner selection, deployment, or combined ROI+prompt run occurred.

Candidate selection was informed by the post-failure R3B-A salvage analysis. R3C is a new preregistered comparative milestone and does not retroactively alter R3B-A. Because final150 has been repeatedly used in prior controlled studies, R3C is treated as exploratory design selection rather than independent confirmation.

## Completed preparation

- Frozen real-C3 provenance: PASS; retrieval and baseline Qwen were not rerun.
- Unique persisted C3 pages: 329.
- Deterministic 288-DPI tiles: 2,961 positions / 2,938 unique crop hashes.
- Exact-compatible R3A embedding reuse: 1,290 unique hashes.
- R3C-owned embedding cache: 1,648 unique hashes / 437,275,376 bytes.
- Exactly one ROI was selected for each of 150 queries, but no final150 Qwen generation used it.

## Fail-closed gate

The exact Arm B prompt SHA-256 was `4c6f244efeb618a04994b2b7f3b3eeffff69fa172230ddbeb68aaf586dfe39f4`. On the deterministic 10-sample non-final150 technical population:

- 4 outputs hit the frozen 64-token ceiling;
- 2 never reached the `Final answer:` marker;
- 2 reached the marker but were blank or visibly incomplete at the ceiling;
- 0 showed pathological repetition.

The protocol requires fail-closed on any truncation and forbids increasing `max_new_tokens` or changing the prompt after this gate. Therefore R3C did not create `R3C_PREREGISTERED_CONFIG.json`, did not run either final150 arm, and did not call the evaluator.

## Decision

**SHOOTOUT_INCOMPLETE**

No R3C winner is claimed. No main scientific results lock or final scientific tag is created.

R3C is an exploratory internal design-selection study on the already exposed final150 population and is not presented as independent confirmation.

No R3C configuration was changed after final150 scientific scores became visible; no R3C scientific score became visible.

R3C did not combine ROI and evidence-focused prompting.

R1 remains the safe rollback: ColPali C3 + Qwen3-VL-8B NF4.
