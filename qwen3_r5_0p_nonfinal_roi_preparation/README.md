# R5.0P — Frozen Non-Final Single-ROI Population Preparation

Procedural preparation only. This project applies the already-frozen R3C ROI
policy to the exact 20-sample non-final R4 technical cohort. It may render and
score ROI candidates with the frozen ColPali model, but it never imports or
loads Qwen and never performs answer generation or quality evaluation.

Execution is split at the required locks:

1. Commit policy, implementation, rollback point, and tests.
2. Run `scripts/prepare_selection.py`; then commit the raw selection lock.
3. Run tests and `pip check`.
4. Run `scripts/finalize_r5_0p.py`; then commit the final preparation artifacts.

R5.0R, R5.1, and final150 are not authorized here.
