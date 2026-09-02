# HYBRID-V1-OPT-2 Routed Runtime Validation

Final decision: `HYBRID_V1_ROUTED_RUNTIME_PASS`
Secondary tail target: `P95_TARGET_PASS`

New runtime outputs are engineering-only and were not quality-evaluated.

```json
{
  "final_decision": "HYBRID_V1_ROUTED_RUNTIME_PASS",
  "secondary_p95_decision": "P95_TARGET_PASS",
  "runtime": {
    "schema_version": 1,
    "status": "COMPLETE",
    "population": "FULL1091",
    "A0_count": 756,
    "A3_count": 335,
    "A3_activation_rate": 0.307057745187901,
    "full": {
      "n": 1091,
      "mean_ms": 2920.339092575619,
      "median_ms": 2139.24,
      "p50_ms": 2139.24,
      "p90_ms": 4146.12,
      "p95_ms": 5664.02,
      "p99_ms": 8704.63,
      "max_ms": 8994.82,
      "std_population_ms": 1456.150624785893,
      "mean_generation_ms": 2766.5467277726857
    },
    "A0_routed": {
      "n": 756,
      "mean_ms": 2193.684113756614,
      "median_ms": 2064.395,
      "p50_ms": 2064.32,
      "p90_ms": 2461.6,
      "p95_ms": 3090.15,
      "p99_ms": 4201.85,
      "max_ms": 5996.53,
      "std_population_ms": 463.55412272674903,
      "mean_generation_ms": 2040.3295899470897
    },
    "A3_routed": {
      "n": 335,
      "mean_ms": 4560.193313432836,
      "median_ms": 3945.89,
      "p50_ms": 3945.89,
      "p90_ms": 8122.79,
      "p95_ms": 8677.0,
      "p99_ms": 8794.17,
      "max_ms": 8994.82,
      "std_population_ms": 1593.6750338169352,
      "mean_generation_ms": 4405.412865671642
    },
    "timing_contract": {
      "status": "HISTORICAL_READER_E2E_BOUNDARIES_REUSED_WITH_MANDATED_CUDA_SYNCHRONIZATION",
      "includes": [
        "image open and RGB conversion",
        "exact arm message construction",
        "processor chat-template tokenization and image preparation",
        "device transfer",
        "model prefill and deterministic generation",
        "decode",
        "reader-path cleanup"
      ],
      "excludes": [
        "model load",
        "route decision",
        "retrieval",
        "quality evaluation"
      ],
      "clock": "time.perf_counter",
      "cuda_sync_before_reader_e2e": true,
      "cuda_sync_before_generation": true,
      "cuda_sync_after_generation": true,
      "cuda_sync_after_reader_e2e": true,
      "quality_warmup_generations": 0
    },
    "quality_authority": {
      "authority": "FROZEN_OPT1_OFFLINE_REPLAY_ONLY",
      "A0": {
        "acc": 0.29138278689636626,
        "f1": 0.34834328934540887
      },
      "A3": {
        "acc": 0.3165004742563651,
        "f1": 0.3710393103046938
      },
      "P3_T09": {
        "acc": 0.3121053230802556,
        "f1": 0.3689507447996881,
        "delta_vs_A0_acc_pp": 2.0722536183889364,
        "delta_vs_A0_f1_pp": 2.060745545427922,
        "delta_vs_A3_acc_pp": -0.4395151176109502,
        "delta_vs_A3_f1_pp": -0.20885655050056906
      },
      "status": "NO_NEW_QUALITY_EVALUATION"
    }
  },
  "estimate_vs_actual": {
    "schema_version": 1,
    "estimate": {
      "mean_ms": 2878.763519706691,
      "median_ms": 2053.02,
      "p95_ms": 5604.53,
      "A3_activation_rate": 0.307057745187901
    },
    "actual": {
      "mean_ms": 2920.339092575619,
      "median_ms": 2139.24,
      "p95_ms": 5664.02,
      "A3_activation_rate": 0.307057745187901
    },
    "delta": {
      "mean_ms": 41.57557286892779,
      "mean_percent": 1.4442163305294284,
      "median_ms": 86.2199999999998,
      "p95_ms": 59.49000000000069,
      "A3_activation_rate": 0.0,
      "A3_count": 0,
      "A0_count": 0
    },
    "policy_unchanged_after_runtime_observation": true
  },
  "cuda": {
    "schema_version": 1,
    "peak_allocated_mib": 8395.24,
    "peak_reserved_mib": 8544.0,
    "OOM_count": 0,
    "CPU_offload_count": 0,
    "gpu": "NVIDIA GeForce RTX 3060"
  },
  "call_accounting": {
    "schema_version": 1,
    "local_reader": {
      "started_attempts": 1091,
      "successful": 1091,
      "failed_attempts": 0,
      "resume_attempts": 0,
      "duplicate_completed_calls": 0,
      "one_selected_arm_per_query": true
    },
    "external": {
      "OpenAI": 0,
      "GPT_evaluator": 0,
      "other_external": 0
    },
    "quality": {
      "new_outputs_evaluated": false,
      "new_ACC_F1": false,
      "new_p_value_CI": false
    }
  },
  "frozen_quality_authority": {
    "authority": "FROZEN_OPT1_OFFLINE_REPLAY_ONLY",
    "A0": {
      "acc": 0.29138278689636626,
      "f1": 0.34834328934540887
    },
    "A3": {
      "acc": 0.3165004742563651,
      "f1": 0.3710393103046938
    },
    "P3_T09": {
      "acc": 0.3121053230802556,
      "f1": 0.3689507447996881,
      "delta_vs_A0_acc_pp": 2.0722536183889364,
      "delta_vs_A0_f1_pp": 2.060745545427922,
      "delta_vs_A3_acc_pp": -0.4395151176109502,
      "delta_vs_A3_f1_pp": -0.20885655050056906
    },
    "status": "NO_NEW_QUALITY_EVALUATION"
  },
  "labels": [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_ROUTING_OPTIMIZATION",
    "OUTCOME_GUIDED_POLICY_SELECTION",
    "NOT_INDEPENDENT_CONFIRMATION"
  ],
  "deviations": {
    "schema_version": 1,
    "status": "ANALYSIS_PATH_SERIALIZATION_BUGFIX_ONLY",
    "failed_attempts": 0,
    "resume_attempts": 0,
    "quality_retries": 0,
    "manual_answer_edits": 0,
    "route_retuning": false,
    "text_budget_change": false,
    "model_config_change": false,
    "runtime_implementation_was_exact_preregistered_commit": true,
    "runtime_raw_changed_after_lock": false,
    "analysis_bugfix": "Use repository-relative artifact names when the locked preregistration file is outside outputs/.",
    "analysis_bugfix_effect_on_metrics": "NONE",
    "timing_contract_status": "HISTORICAL_READER_E2E_BOUNDARIES_REUSED_WITH_MANDATED_CUDA_SYNCHRONIZATION"
  },
  "runtime_lock_sha256": "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09",
  "acceptance": "PASS_PENDING_FINAL_TAG_VERIFICATION",
  "recommended_next_milestone": "HYBRID-V1-FINAL — THESIS RESULT CONSOLIDATION"
}
```

STOP.
