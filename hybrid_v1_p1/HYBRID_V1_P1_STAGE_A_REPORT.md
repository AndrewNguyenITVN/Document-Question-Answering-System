# HYBRID-V1-P1 Stage A report

Status: `RAW LOCKED / STOP`. This report contains no newly calculated ACC or F1.

Scientific status: `REUSED_MMLONGBENCH_V1`, `POST_SELECTION_HYBRID_EVALUATION`, `NOT_INDEPENDENT_CONFIRMATION`, `BENCHMARK_FOCUSED_OPTIMIZATION_TRACK`, `NO_EXTERNAL_GENERALIZATION_CLAIM`.

Dataset: exact MMLongBench-Doc V1 `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`; 1,091 QA, 135 documents, 847 answerable, 244 unanswerable.

A0 was reused from BFULL-Q3 with zero Qwen reruns and zero evaluator reruns. C3 matched 1,091/1,091 and ColPali was not rerun.

## Local generation

| Arm | Rows | Qwen calls | Mean generation ms | P95 generation ms | Peak CUDA allocated MiB | Token ceiling | Blank | Repetition |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 | 1091 | 1091 | 1463.54 | 4882.59 | 6865.49 | 74 | 0 | 3 |
| A2 | 1091 | 1091 | 3496.94 | 7949.85 | 8246.37 | 84 | 0 | 2 |
| A3 | 1091 | 1091 | 3741.44 | 8400.36 | 8395.24 | 93 | 0 | 3 |

## Firewall

External evaluator calls: **0**. OpenAI API calls: **0**. No quality inspection, filtering, tuning, or quality retry occurred.

Future evaluation is not authorized. The primary next phase requires exactly 1,091 A3-only evaluator payloads. Optional later A1+A2 evaluation would require 2,182 additional payloads.

STOP: explicit user authorization is required before any evaluator call.
