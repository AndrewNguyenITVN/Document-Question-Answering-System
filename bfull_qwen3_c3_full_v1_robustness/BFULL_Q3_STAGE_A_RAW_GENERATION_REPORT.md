# BFULL-Q3 Stage A Raw Generation Report

Scientific status: POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION; FULL_V1_REUSED_POPULATION; NOT_INDEPENDENT_CONFIRMATION; NO_TUNING; FROZEN_READER_TREATMENT.

Preregistration commit: `f19d527d81828da19857fcfe3470ee835201c707`. Raw-lock commit: `f8168514ee560e449fe49395c5e61710a82b6d60`.

Dataset: MMLongBench-Doc V1 `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`, 1,091 QA / 135 documents / 847 answerable / 244 unanswerable. QA SHA `764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876`; PDF aggregate SHA `46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34`.

Historical old-BFULL raw/evaluated predictions are AVAILABLE. Evaluator compatibility is BASELINE_EVALUATOR_EXACT_MATCH. Old overall ACC/F1: 0.28680597/0.23607023; answerable: 0.21948679/0.25501414; unanswerable: 0.52049180/0.00000000.

C3 identity: 1,091/1,091 matched; 0 mismatches; exact historical page-image bytes reused; retrieval and rendering were not rerun.

Qwen3 raw rows/calls: 1091/1091; calls/query 1.0; missing 0; duplicates 0. Token ceiling / blank / incomplete / pathological repetition: 7 / 0 / 7 / 1.

Model loads: 1; load latency ms: [9647.89]. Generation mean/median/P95/max ms: {'mean': 2023.605325389551, 'median': 1898.43, 'p95': 2924.7, 'max': 5319.72}. End-to-end reader ms: {'mean': 2148.64912923923, 'median': 2024.82, 'p95': 3064.2, 'max': 5447.83}. Peak CUDA allocated/reserved MiB: 6911.63/6990.0; peak CPU RSS MiB: 1610.88; OOM/offload: 0/False.

Raw prediction SHA: `da698a5778699fc38758dc10cdef415cb1beec943f55a613c3754687c52f6f76`. Evaluator calls before raw lock: 0. ACC/F1 from the new arm were not calculated. Old 3B and retrieval were not rerun.

External evaluator payloads requiring explicit authorization: **1091**. No external request has occurred.

Acceptance: 80/80 passed, 0 pending/failed. STOP before evaluator.
