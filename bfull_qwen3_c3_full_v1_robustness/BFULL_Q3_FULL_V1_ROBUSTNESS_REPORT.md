# BFULL-Q3 Full-V1 Reader Robustness Report

Scientific status: POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION; FULL_V1_REUSED_POPULATION; NOT_INDEPENDENT_CONFIRMATION.

Evaluated-lock commit: `10382dfe4c583fc466fc17657f8ce29b9dac0cca`. Raw-lock commit: `f8168514ee560e449fe49395c5e61710a82b6d60`.

## Primary — Answerable 847

Old 3B ACC/F1: 21.9487% / 25.5014%.
Qwen3 ACC/F1: 29.1383% / 34.8343%.
Delta ACC/F1: +7.1896 / +9.3329 pp.
Paired bootstrap 95% CI ACC/F1 (pp): [4.6633206513771395, 9.828216598477956] / [6.422466372599955, 12.347551620326874].
Document-cluster bootstrap 95% CI ACC/F1 (pp): [4.582505581953189, 9.74941494140201] / [6.4745850337521835, 12.121435871776587].
McNemar rescues/regressions/both-correct/both-wrong/p: 96 / 35 / 157 / 559 / 9.395317211688933e-08.
Strength: **FULL_READER_GAIN_STRONG**. R1 relationship: **SAME_DIRECTION_LARGER**.

## Secondary Full-V1 1091

Old ACC/F1: 28.6806% / 23.6070%. Qwen3: 39.9451% / 33.5328%. Delta: +11.2645 / +9.9258 pp.
Full McNemar rescues/regressions/p: 169 / 46 / 1.0245890722131934e-17.
Full paired F1 CI pp: [7.2323536380311975, 12.739834712325692]; cluster F1 CI pp: [7.210238469750996, 12.606114045573912].

## Unanswerable diagnostic 244

Old ACC/F1: 52.0492% / 0.0000%. Qwen3: 77.4590% / 0.0000%. Delta: +25.4098 / +0.0000 pp.
Unanswerable rescues/regressions/both-correct/both-wrong: 73 / 11 / 116 / 44.

## Frozen answerable subgroups (descriptive)

- single_page: n=478; old/new ACC 29.2403%/38.9168%; old/new F1 33.3179%/44.7707%; delta +9.6765/+11.4528 pp.
- cross_page: n=360; old/new ACC 12.5380%/16.1192%; old/new F1 14.8476%/20.3254%; delta +3.5812/+5.4778 pp.
- text_layout: n=379; old/new ACC 22.8498%/31.7835%; old/new F1 25.9284%/37.8803%; delta +8.9337/+11.9520 pp.
- table: n=217; old/new ACC 16.6432%/22.1350%; old/new F1 19.7894%/27.3692%; delta +5.4918/+7.5798 pp.
- chart_figure: n=463; old/new ACC 19.7774%/27.1998%; old/new F1 23.1821%/32.7529%; delta +7.4224/+9.5708 pp.

## Engineering profile

Qwen calls/model loads: 1091/1; generation mean/median/P95 ms: 2023.61/1898.43/2924.70; end-to-end mean ms: 2148.65.
Peak CUDA allocated/reserved MiB: 6911.63/6990.0; peak CPU RSS MiB: 1610.88; OOM/offload: 0/False.
Frozen anomalies — ceiling/blank/incomplete/repetition: 7/0/7/1. No anomaly was repaired or excluded.

## Interpretation and decision

The frozen Qwen3 reader improves both ACC and F1 over the frozen old 3B reader on the full answerable V1 population under identical C3 inputs. Preregistered strength: FULL_READER_GAIN_STRONG. Relationship to locked R1 final150: SAME_DIRECTION_LARGER. This is post-selection full-population robustness validation on a reused V1 population, not independent test confirmation.

Next milestone: **MOVE_TO_SYSTEM_AND_DEPLOYMENT_VALIDATION**. No additional quality experiment was started.
