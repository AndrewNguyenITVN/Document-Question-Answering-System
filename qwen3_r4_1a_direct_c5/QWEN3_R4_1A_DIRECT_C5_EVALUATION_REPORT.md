# Qwen3 R4.1A Direct-C5 Evaluation Report

## 1. Scientific status

R4.1A is an exploratory internal design-selection study on the previously exposed final150 population. It evaluates the missing direct Qwen3-C5 control and is not presented as independent external confirmation.

## 2. Exploratory limitation

Candidate selection was informed by prior controlled experiments and R4.0 technical findings. This result must not be presented as independent external confirmation or universal C5 optimality.

## 3. Provenance

Starting R4.0 commit: `57e48b18f79233099b79625ee0a7f2007cd3d684`. R1/R2/R3B-A tags, R3C failure state, R4.0 state, and frozen evaluator/scorer all passed verification.

## 4. Persisted C5 verification

150 rows, 150 unique samples, 750 logical page slots, 468 unique images, SHA `b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772`. All paths/hashes/order passed. Retrieval and embeddings were not rerun.

## 5. Frozen C3 baseline

ACC 30.3292%; F1 37.2900%. Frozen persisted R1 rows were reused; C3 was not rerun.

## 6. Exact Qwen configuration

Qwen/Qwen3-VL-8B-Instruct at revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`; NF4 double quantization; BF16 compute; SDPA; processor 200704–401408 pixels; max_new_tokens=64; deterministic; one call/query; frozen R1 prompt SHA `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`.

## 7. Preregistration

Preregistration commit: `cbca2cfde57eb6556c8db0d9680c257d19d9ce46`. Population, configuration, statistics, subgroups, gates, labels, and failure rules were frozen before generation.

## 8. Raw-lock verification

150/150 raw rows were locked and committed at `138323dbbdc8345e10f1d72e5bcbb70f0070524c` before the first evaluator call. Raw SHA: `93ba0852127ad08f49e8617baa8ad5981fb99837105fcdfa24f3b10dd70b6544`.

## 9. Overall ACC/F1

Direct C5: ACC 30.9831%; F1 36.4507%.

## 10. C5 minus C3

ACC +0.6539 pp; F1 -0.8393 pp.

## 11. Paired bootstrap

ACC 95% CI: [-3.5460 pp, +4.8161 pp]. F1 95% CI: [-5.8829 pp, +4.1350 pp]. 10,000 draws.

## 12. Document-cluster bootstrap

ACC 95% CI: [-4.3370 pp, +5.5241 pp]. F1 95% CI: [-6.6066 pp, +5.1282 pp]. 10,000 draws over doc_id clusters.

## 13. McNemar transitions

Rescues 6; regressions 5; both correct 42; both wrong 97; exact two-sided p=1.

## 14. Evidence-added vs no-new-evidence analysis

- C5_ADDS_AUDITED_EVIDENCE: n=31; C3 11.0144% ACC / 14.5297% F1; C5 21.4365% / 26.0601%; delta +10.4221 pp ACC / +11.5304 pp F1.
- C5_ADDS_NO_NEW_AUDITED_EVIDENCE: n=119; C3 35.3608% ACC / 42.7201% F1; C5 33.4700% / 39.0483%; delta -1.8908 pp ACC / -3.6718 pp F1.

Conditioned frozen C5 evidence coverage:

- COMPLETE: n=102; C3 42.7042% ACC / 50.0670% F1; C5 43.6026% / 48.3420%; delta +0.8984 pp ACC / -1.7250 pp F1.
- NONE: n=21; C3 0.0000% ACC / 0.0000% F1; C5 0.0000% / 0.0000%; delta +0.0000 pp ACC / +0.0000 pp F1.
- PARTIAL: n=27; C3 7.1685% ACC / 9.0023% F1; C5 7.4074% / 9.3023%; delta +0.2389 pp ACC / +0.3001 pp F1.

## 15. Single-page

n=87; C3 40.1464% ACC / 47.8457% F1; C5 41.1996% / 46.8545%; delta +1.0533 pp ACC / -0.9912 pp F1.

## 16. Cross-page

n=63; C3 16.7721% ACC / 21.5642% F1; C5 16.8745% / 20.8450%; delta +0.1024 pp ACC / -0.7192 pp F1.

## 17. Text/layout

n=71; C3 30.5311% ACC / 37.0548% F1; C5 33.2508% / 38.7018%; delta +2.7198 pp ACC / +1.6470 pp F1.

## 18. Table

n=37; C3 18.2830% ACC / 21.8216% F1; C5 26.3514% / 30.4688%; delta +8.0684 pp ACC / +8.6471 pp F1.

## 19. Chart/figure

n=78; C3 32.3075% ACC / 41.6527% F1; C5 31.0255% / 37.5192%; delta -1.2821 pp ACC / -4.1335 pp F1.

## 20. Latency

Direct C5 mean 3642.46 ms, median 3301.76 ms, P95 5481.11 ms, max 7529.84 ms. Frozen C3 mean 2121.78 ms.

## 21. CUDA / CPU / OOM

Peak CUDA allocated 7841.95 MiB; reserved 7980.00 MiB; CPU RSS 1733.00 MiB; OOM 0; offload false; failures 0. Reserved is allocator telemetry, not physical dedicated VRAM.

## 22. Practical quality gate

FAIL: {"delta_acc_pp_nonnegative": true, "delta_f1_pp_at_least_3": false, "rescues_greater_than_regressions": true}

## 23. Engineering gate

FAIL: {"complete_150": true, "cpu_offload_zero": true, "mean_latency_at_most_4000_ms": true, "no_agent": true, "no_new_model": true, "no_ocr": true, "no_systematic_truncation_or_repetition": false, "one_call_per_query": true, "oom_zero": true, "p95_latency_at_most_6000_ms": true, "peak_cuda_under_10000_mib": true}

## 24. Strength classification

`DIRECT_C5_NOT_SUPPORTED`

## 25. Exact R4.1A decision

`DIRECT_C5_WEAK_OR_MIXED`

## 26. Interpretation

The stronger Qwen3 reader benefits from at least one aspect of the broader persisted C5 candidate context under this exploratory final150 evaluation, but the preregistered practical gate determines whether that gain is sufficient.

## 27. Implication for SLEUTH/context refinement

Next recommended milestone: `R4.0B_PAGE_SELECTION_ONLY_GATE`. It is a recommendation only and was not executed.

## 28. Limitations

Reused/exposed final150, one model/configuration, one consumer GPU, frozen evaluator dependency, descriptive subgroups, and non-causal page-addition/context-burden analyses.

## 29. Deviations

1 deviations. No post-generation configuration change or score-driven tuning.

## 30. Reproducibility

Acceptance 60/60; pytest PASS; pip check PASS. Exact configs, raw/evaluated rows, telemetry, statistics, transitions, subgroup and page-addition artifacts are persisted.

## 31. STOP confirmation

R4.1A reused exact persisted C5; did not rerun retrieval; used one frozen Qwen3 call/query; did not run SLEUTH, ROI, OCR, a new model, or an agent; did not modify or deploy historical systems; and did not run the recommended next milestone.

STOP.
