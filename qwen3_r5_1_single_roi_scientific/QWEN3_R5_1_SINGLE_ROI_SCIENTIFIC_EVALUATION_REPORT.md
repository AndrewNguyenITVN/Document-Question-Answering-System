# Qwen3 R5.1 Single-ROI Scientific Evaluation

## 1. Scientific status
EXPLORATORY / REUSED_FINAL150 / INTERNAL_DESIGN_SELECTION / NOT_INDEPENDENT_CONFIRMATION.
## 2. Exploratory/reused-final150 limitation
R5.1 is an exploratory internal design-selection study on the previously exposed final150 population. The population has been reused across earlier controlled studies, so this result is not presented as independent external confirmation.
## 3. Provenance
All locked historical provenance checks passed.
## 4. R5.0R technical authorization
R5.0R authorized R5.1 through its locked deployment-pass technical decision.
## 5. Final150 population verification
150 rows, 150 unique samples, 30 documents, exact R1 order.
## 6. Frozen C3 baseline
ACC 30.3292%; F1 37.2900%; no rerun.
## 7. Frozen single-ROI preparation
150/150 selections; C1/C2/C3 source counts 51/56/43; zero mismatches.
## 8. Exact ROI policy provenance
288 DPI, 3x3 overlapping half-page regions, query-conditioned MaxSim, frozen top-1 selection; verified, never executed.
## 9. Exact treatment definition
C3 + one frozen high-resolution ROI with the frozen provenance label, four ordered images and one Qwen call.
## 10. Exact Qwen configuration
Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4 double quantization, BF16, SDPA, processor 200704–401408, 64 deterministic tokens.
## 11. Answer prompt / ROI label
Prompt `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`; label `860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9`.
## 12. Preregistration
Population, treatment, gates, statistics, evaluator, failure rules and stop rule were frozen before generation in commit `181d30a8ff84f65bf35ccb45cd49ae82d37b14ca`.
## 13. Raw-lock verification
150 raw rows locked in commit `8121661f33e00d5c7780e343f712395bac454a24` before evaluator access.
## 14. Frozen evaluator
GPT-4o `gpt-4o-2024-08-06`, frozen extraction prompt and exact score_answer; 150 evaluated rows, zero manual edits. 123 rows succeeded on attempt 1, 25 on attempt 2 and 2 on attempt 3 under the frozen identical-config transport retry rule; zero failed rows.
## 15. Overall ACC/F1
Single ROI ACC 30.6915%; F1 37.1268%.
## 16. ROI minus C3
ACC +0.3623 pp; F1 -0.1632 pp.
## 17. Paired bootstrap
ACC CI [-2.3043478260869583, 3.086956521739126]; F1 CI [-3.2916878992311993, 3.067704795293186]; 10,000 draws.
## 18. Document-cluster bootstrap
ACC CI [-2.3513753327417897, 3.0908015380065046]; F1 CI [-3.4478206582311435, 3.049730247563182]; 10,000 draws over doc_id.
## 19. McNemar transitions
Rescues 3; regressions 2; both correct 45; both wrong 100; exact p 1.000000.
## 20. Single-page
{'n': 87, 'C3': {'n': 87, 'acc': 0.40146373513218647, 'f1': 0.47845678022603044, 'precision': 0.5919888975678004, 'recall': 0.40146373513218647}, 'SINGLE_ROI': {'n': 87, 'acc': 0.4192048645674688, 'f1': 0.49620167642679985, 'precision': 0.6078470536228298, 'recall': 0.4192048645674688}, 'delta': {'acc': 0.017741129435282332, 'f1': 0.01774489620076941, 'acc_percentage_points': 1.7741129435282332, 'f1_percentage_points': 1.774489620076941}}
## 21. Cross-page
{'n': 63, 'C3': {'n': 63, 'acc': 0.16772121034793847, 'f1': 0.21564155616163516, 'precision': 0.30189817862628926, 'recall': 0.16772121034793847}, 'SINGLE_ROI': {'n': 63, 'acc': 0.1518481944749226, 'f1': 0.18943438122614104, 'precision': 0.2517483224189506, 'recall': 0.1518481944749226}, 'delta': {'acc': -0.015873015873015872, 'f1': -0.026207174935494126, 'acc_percentage_points': -1.5873015873015872, 'f1_percentage_points': -2.620717493549413}}
## 22. Text/layout
{'n': 71, 'C3': {'n': 71, 'acc': 0.3053107345221177, 'f1': 0.3705480709584677, 'precision': 0.4712404815450078, 'recall': 0.3053107345221177}, 'SINGLE_ROI': {'n': 71, 'acc': 0.3129653579146469, 'f1': 0.3734544607048728, 'precision': 0.46292792524874854, 'recall': 0.3129653579146469}, 'delta': {'acc': 0.007654623392529203, 'f1': 0.0029063897464051136, 'acc_percentage_points': 0.7654623392529203, 'f1_percentage_points': 0.29063897464051136}}
## 23. Table
{'n': 37, 'C3': {'n': 37, 'acc': 0.18282988871224165, 'f1': 0.21821631878557873, 'precision': 0.27058823529411763, 'recall': 0.18282988871224165}, 'SINGLE_ROI': {'n': 37, 'acc': 0.18282988871224165, 'f1': 0.21821631878557873, 'precision': 0.27058823529411763, 'recall': 0.18282988871224165}, 'delta': {'acc': 0.0, 'f1': 0.0, 'acc_percentage_points': 0.0, 'f1_percentage_points': 0.0}}
## 24. Chart/figure
{'n': 78, 'C3': {'n': 78, 'acc': 0.3230751620174697, 'f1': 0.4165266551630188, 'precision': 0.5860433171479683, 'recall': 0.3230751620174697}, 'SINGLE_ROI': {'n': 78, 'acc': 0.3172223192081051, 'f1': 0.40233074631271865, 'precision': 0.5498520199607155, 'recall': 0.3172223192081051}, 'delta': {'acc': -0.0058528428093646, 'f1': -0.014195908850300143, 'acc_percentage_points': -0.58528428093646, 'f1_percentage_points': -1.4195908850300143}}
## 25. ROI source-rank analysis
Descriptive only: {'C1': {'n': 51, 'C3': {'n': 51, 'acc': 0.2839052287581699, 'f1': 0.3447420634920635, 'precision': 0.43876262626262624, 'recall': 0.2839052287581699}, 'SINGLE_ROI': {'n': 51, 'acc': 0.29456166524580846, 'f1': 0.35768202208419597, 'precision': 0.4552316644707949, 'recall': 0.29456166524580846}, 'delta': {'acc': 0.010656436487638532, 'f1': 0.012939958592132483, 'acc_percentage_points': 1.0656436487638532, 'f1_percentage_points': 1.2939958592132483}}, 'C2': {'n': 56, 'C3': {'n': 56, 'acc': 0.30893444334764225, 'f1': 0.3931892915333629, 'precision': 0.5406352758583739, 'recall': 0.30893444334764225}, 'SINGLE_ROI': {'n': 56, 'acc': 0.30893444334764225, 'f1': 0.3802270071970982, 'precision': 0.49429510935622756, 'recall': 0.30893444334764225}, 'delta': {'acc': 0.0, 'f1': -0.012962284336264729, 'acc_percentage_points': 0.0, 'f1_percentage_points': -1.2962284336264729}}, 'C3': {'n': 43, 'C3': {'n': 43, 'acc': 0.318936877076412, 'f1': 0.380952380952381, 'precision': 0.47290640394088673, 'recall': 0.318936877076412}, 'SINGLE_ROI': {'n': 43, 'acc': 0.318936877076412, 'f1': 0.37573385518591, 'precision': 0.4571428571428572, 'recall': 0.318936877076412}, 'delta': {'acc': 0.0, 'f1': -0.005218525766470972, 'acc_percentage_points': 0.0, 'f1_percentage_points': -0.5218525766470972}}} No router inference.
## 26. Region-index distribution
{'0': 27, '1': 23, '2': 11, '3': 19, '4': 15, '5': 18, '6': 12, '7': 18, '8': 7}; distribution only.
## 27. Optional mechanism diagnostics
NOT_AVAILABLE because no unambiguous audited join was performed.
## 28. Latency
Mean 2696.17, median 2554.64, P95 3576.65, max 4335.77 ms.
## 29. CUDA / CPU / OOM / offload
Allocated 7340.22 MiB, reserved 7476.00 MiB, CPU RSS 1603.53 MiB, OOM 0, offload 0.
## 30. Practical quality gate
FAIL.
## 31. Engineering gate
PASS.
## 32. Deployment target
PASS.
## 33. Strength classification
`SINGLE_ROI_NOT_SUPPORTED`
## 34. Exact final decision
`SINGLE_ROI_WEAK_OR_MIXED`
## 35. Interpretation
This is a C3 + one frozen ROI treatment, not a perfectly isolated crop-only causal effect.
## 36. Thesis implication
The preregistered practical and engineering gates determine whether this is the sole selected minimal upgrade.
## 37. Limitations
Reused final150, internal design selection, no independent confirmation, one hardware configuration.
## 38. Deviations
One pre-request checkpoint initialization repair aligned missing-file handling with frozen R1 behavior. It occurred before API client creation and before any external request; no frozen scientific setting or artifact changed. Identical-config evaluator retries were within the preregistered retry policy and are fully recorded.
## 39. Reproducibility
All identities, raw/evaluated rows, seeds, telemetry and gates are persisted and hashed.
## 40. Stop-rule application
Applied: True.
## 41. Recommended next milestone
`STOP_QUALITY_OPTIMIZATION_AND_MOVE_TO_SYSTEM_VALIDATION`; not started automatically.
## 42. STOP confirmation
No R6, deployment mutation, paper mutation, or further quality experiment was started.
