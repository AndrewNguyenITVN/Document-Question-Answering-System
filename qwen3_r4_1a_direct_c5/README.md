# R4.1A — locked direct Qwen3-C5 evaluation

Exploratory internal design-selection study on reused final150. The only
candidate is exact persisted ColPali C5 followed by the frozen Qwen3-VL-8B
NF4 reader with one generation call per query.

The workflow is deliberately split by Git locks:

1. `prepare_r4_1a.py`, tests, preregistration commit.
2. `generate_r4_1a.py`, `lock_raw_r4_1a.py`, raw-lock commit.
3. `evaluate_r4_1a.py`, then `finalize_r4_1a.py`, final commit and tag.

No evaluator is imported by the generation module.

