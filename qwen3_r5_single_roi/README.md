# R5.0 — Real-C3 + Single-ROI Technical Feasibility Gate

This project implements the non-final150 preflight and fail-closed rules for R5.0.
It never computes ROI selections. If no already-selected, document-disjoint non-final
technical cohort exists, it records `R5_0_TECH_POPULATION_UNAVAILABLE` and stops
before loading Qwen.

Run order:

1. Commit the rollback point, technical configuration, source, and tests.
2. `python qwen3_r5_single_roi/scripts/prepare_r5_0.py`
3. `python -m pytest qwen3_r5_single_roi/tests -q`
4. `python qwen3_r5_single_roi/scripts/finalize_r5_0.py --tests-pass --pip-check-pass`

No R5.1 or final150 generation is authorized by these commands.
