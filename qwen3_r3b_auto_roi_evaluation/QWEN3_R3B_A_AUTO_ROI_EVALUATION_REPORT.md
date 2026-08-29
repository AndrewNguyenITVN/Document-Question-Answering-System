# Qwen3 R3B-A locked AUTO-ROI evaluation report

Scientific status: **SUPPLEMENTARY / POST-FAILURE / SALVAGE ANALYSIS**.

R3B-A does not retroactively complete R3A.

## Result

Decision: **AUTO_ROI_WEAK_SIGNAL**
Protocol recommendation: **STOP_AND_REVIEW_COST_BENEFIT**
Next diagnostic (not executed): **ONE_CALL_EVIDENCE_FOCUSED_REASONING_DIAGNOSTIC**

Frozen R2 Gold-page Oracle: ACC 0.359551, F1 0.399501.
AUTO-ROI Arm A: ACC 0.392884, F1 0.433328.
Delta: ACC +0.033333, F1 +0.033827.

## Paired inference

Paired bootstrap ACC 95% CI: [-0.026666666666666672, 0.09333333333333332]; F1: [-0.03113704139726442, 0.10067994365055505].
Document-cluster bootstrap ACC 95% CI: [-0.028985507246376774, 0.09868421052631576]; F1: [-0.039668602569706446, 0.10890928207675388].
McNemar exact: rescues 13, regressions 8, p=0.38331031799316406.
Oracle95: rescued 13, still zero 82.

## Descriptive subgroups

- single_page: n=87, baseline ACC/F1=0.440965/0.476571, Arm A=0.463953/0.507723, delta=+0.022989/+0.031152.
- cross_page: n=63, baseline ACC/F1=0.247122/0.285664, Arm A=0.294741/0.328649, delta=+0.047619/+0.042985.
- text_layout: n=71, baseline ACC/F1=0.377691/0.419001, Arm A=0.391776/0.441525, delta=+0.014085/+0.022524.
- table: n=37, baseline ACC/F1=0.189189/0.212121, Arm A=0.297297/0.328358, delta=+0.108108/+0.116237.
- chart_figure: n=78, baseline ACC/F1=0.399693/0.455125, Arm A=0.399693/0.448576, delta=+0.000000/-0.006549.

## Frozen resource telemetry

Inherited Arm A generation mean/median/P95/max ms: 2732.01/2422.73/5031.81/9350.27.
Peak CUDA allocated/reserved MB: 9810.92/10002.00; OOM=0; CPU offload=False.
CUDA allocator telemetry is not physical dedicated VRAM.

## Interpretation limit

Arm A uses correct gold pages plus AUTO ROI. This result does not validate production C3+ROI and does not show that ColPali region retrieval solves the benchmark.

R1 remains the safe operational/research baseline: ColPali C3 + Qwen3-VL-8B NF4.
