# DEV Mechanism Report

STATUS = DEV_DIAGNOSTIC_COMPLETE

No Qwen or external evaluator call was made. Gold evidence was loaded only after the raw retrieval outputs and lock were committed.

| Arm | Text Hit | Text Recall | Text AllRecall | Union Hit | Union Recall | Union AllRecall |
|---|---:|---:|---:|---:|---:|---:|
| D0_A3_FROZEN | 70.00 | 66.88 | 63.75 | 93.75 | 92.50 | 91.25 |
| D1_SPAN_BGE | 72.50 | 68.75 | 65.00 | 93.75 | 93.12 | 92.50 |
| D2_FLAT_CE | 92.50 | 89.38 | 86.25 | 97.50 | 97.50 | 97.50 |
| D3_SPAN_CE | 91.25 | 86.88 | 82.50 | 98.75 | 98.12 | 97.50 |

## Mechanism deltas versus D0

- D1 structure only: union Recall +0.62 pp; union AllRecall +1.25 pp.
- D2 cross-encoder only: union Recall +5.00 pp; union AllRecall +6.25 pp.
- D3 structure + cross-encoder: union Recall +5.62 pp; union AllRecall +6.25 pp.

These DEV results are diagnostic only. The preregistered D3 design is not tuned from them.
