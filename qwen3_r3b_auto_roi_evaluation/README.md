# R3B-A locked AUTO-ROI salvage evaluation

This project evaluates only the 150 pre-existing, pre-evaluator-locked R3A
Arm A predictions.  It contains no Qwen, ColPali, PDF-rendering, ROI-ranking,
or Arm B execution path.

Order of operations:

1. `python src/prepare_r3b_a.py`
2. commit the rollback point, provenance verification, preregistration, code,
   and tests
3. `python src/evaluate_r3b_a.py`
4. commit the evaluated checkpoint and evaluated lock
5. `python src/analyze_r3b_a.py`
6. `python src/finalize_r3b_a.py`

R3B-A is a supplementary post-failure salvage analysis. It does not
retroactively complete the failed R3A cross-arm experiment.
