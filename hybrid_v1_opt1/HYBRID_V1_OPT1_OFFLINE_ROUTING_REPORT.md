# HYBRID-V1-OPT-1 Offline Deterministic Routing Search

This result is benchmark-tuned, post-selection, outcome-guided optimization on reused MMLongBench V1. It is not independent confirmation.

Final decision: `HYBRID_V1_ROUTING_CANDIDATE_READY`

## Frozen scope

- Qwen calls: 0
- OpenAI calls: 0
- Evaluator calls: 0
- ColPali/BGE reruns: 0/0
- A1/A2 evaluations: 0/0

## Selection

Selected: `P3-T09` / `TOP1_BGE_SCORE`

```text
if not EMPTY_TEXT_CHANNEL and top1_bge_score >= 0.6046266555786133: route A3
else: route A0
```

- Answerable ACC: 31.210532%
- Answerable F1: 36.895074%
- Delta vs A0: ACC +2.072254 pp; F1 +2.060746 pp
- Estimated mean reader E2E: 2878.764 ms
- Estimated P95 reader E2E: 5604.530 ms
- A3 activation: 30.7058%

Estimated latency is a counterfactual replay of aligned historical per-sample telemetry and cannot establish deployment PASS. Runtime validation is required.

## Locked result payload

```json
{
  "schema_version": 1,
  "final_decision": "HYBRID_V1_ROUTING_CANDIDATE_READY",
  "labels": [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_ROUTING_OPTIMIZATION",
    "OUTCOME_GUIDED_POLICY_SELECTION",
    "NOT_INDEPENDENT_CONFIRMATION"
  ],
  "input_verification": {
    "schema_version": 1,
    "status": "PASS",
    "starting_commit_required": "b55d28e42202276baa03121f8f952a3ed1065e92",
    "current_branch_start_is_ancestor": true,
    "dataset_revision": "2ff6aa9237fc777b6627dc57a486e9225ac5fb86",
    "rows": 1091,
    "unique_samples": 1091,
    "answerable": 847,
    "unanswerable": 244,
    "documents": 135,
    "hashes": {
      "stage_b_main_lock_sha256": "59a5e6ba1835fc8b92e1319da3d1f9aa568f8258c1dec49d692ace43a0c3921e",
      "a0_evaluated_sha256": "308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b",
      "a3_raw_sha256": "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e",
      "a3_evaluated_sha256": "0025b45f18656764732923769fce706689dad8a15e4c5757e2b0d46c93fa7967"
    },
    "pairing_sha256": "3d6b755bffcf5dd218c78e3d7b95991da727878a1bf37ac4abd2fca8b2f88171",
    "offline_firewall": {
      "qwen_calls": 0,
      "openai_calls": 0,
      "evaluator_calls": 0,
      "colpali_reruns": 0,
      "bge_query_reruns": 0,
      "a1_a2_evaluations": 0,
      "new_generation": 0
    }
  },
  "external_calls": {
    "qwen": 0,
    "openai": 0,
    "evaluator": 0,
    "colpali_rerun": 0,
    "bge_query_rerun": 0
  },
  "candidate_count": 45,
  "policy_family_count": 9,
  "latency_feasible_a3_activation_bound": 0.48607540590547643,
  "pareto_frontier_policy_ids": [
    "P0",
    "P4-T12",
    "P4-T10",
    "P4-T09",
    "P3-T09",
    "P3-T07",
    "P3-T06",
    "P3-T04",
    "P3-T03",
    "P3-T02",
    "P3-T01",
    "P6-T01"
  ],
  "selection_provenance": [
    "eligible_candidates=9",
    "best_feasible_f1=0.3689507447996881",
    "secondary shortlist retained policies within 0.25 pp F1 of best",
    "secondary_max_acc=0.3121053230802556",
    "remaining ties resolved by latency, activation, conditions, scalar-threshold use, then policy_id"
  ],
  "selected_policy": {
    "policy_id": "P3-T09",
    "family": "TOP1_BGE_SCORE",
    "description": "Non-empty and top1_bge_score >= 0.6046266555786133",
    "threshold": 0.6046266555786133,
    "threshold_provenance": [
      "empirical_quantile_0.6"
    ],
    "primary_answerable847": {
      "n": 847,
      "acc": 0.3121053230802556,
      "f1": 0.3689507447996881,
      "precision": 0.4511146905272637,
      "recall": 0.3121053230802556,
      "delta_vs_A0": {
        "acc": 0.020722536183889362,
        "f1": 0.020607455454279222,
        "acc_pp": 2.0722536183889364,
        "f1_pp": 2.060745545427922
      },
      "delta_vs_A3": {
        "acc": -0.004395151176109502,
        "f1": -0.0020885655050056906,
        "acc_pp": -0.4395151176109502,
        "f1_pp": -0.20885655050056906
      },
      "mcnemar_vs_A0": {
        "n": 847,
        "rescues": 27,
        "regressions": 10,
        "both_correct": 243,
        "both_wrong": 567,
        "discordant": 37,
        "exact_two_sided_p": 0.007632078602910042
      }
    },
    "secondary_full1091": {
      "n": 1091,
      "acc": 0.4155391463327009,
      "f1": 0.3553134524851835,
      "precision": 0.4124075017924751,
      "recall": 0.3121053230802556,
      "delta_vs_A0": {
        "acc": 0.016087981803624418,
        "f1": 0.01998570723895765,
        "acc_pp": 1.6087981803624418,
        "f1_pp": 1.998570723895765
      },
      "delta_vs_A3": {
        "acc": -0.0015790037086753084,
        "f1": -0.0016451383205971504,
        "acc_pp": -0.15790037086753084,
        "f1_pp": -0.16451383205971504
      }
    },
    "diagnostic_unanswerable244": {
      "n": 244,
      "acc": 0.7745901639344263,
      "f1": 0.0,
      "precision": 0.0,
      "recall": 0.0,
      "delta_vs_A0": {
        "acc": 0.0,
        "f1": 0.0,
        "acc_pp": 0.0,
        "f1_pp": 0.0
      },
      "delta_vs_A3": {
        "acc": 0.008196721311475419,
        "f1": 0.0,
        "acc_pp": 0.8196721311475419,
        "f1_pp": 0.0
      },
      "f1_artifact_caveat": "MMLongBench unanswerable F1 aggregation artifact; ACC is descriptive only."
    },
    "latency_estimate_full1091": {
      "method": "ESTIMATED_LATENCY_USING_ALIGNED_PER_SAMPLE_HISTORICAL_TELEMETRY",
      "n": 1091,
      "mean_reader_e2e_ms": 2878.763519706691,
      "median_reader_e2e_ms": 2053.02,
      "p95_reader_e2e_ms": 5604.53,
      "a3_count": 335,
      "a0_count": 756,
      "a3_activation_rate": 0.307057745187901,
      "a0_activation_rate": 0.6929422548120989,
      "deployment_pass_not_claimed_from_estimate": true
    },
    "choices_sha256": "f1181145be3ae6530af4668ae4fe41909be43ebe69e7b980f11560cda0f40454",
    "selection_gate": {
      "eligible": true,
      "failure_reasons": []
    },
    "paired_bootstrap": {
      "draws": 10000,
      "seed": 20260914,
      "cluster": null,
      "clusters": null,
      "post_selection_descriptive": true,
      "acc": {
        "delta": 0.020722536183889362,
        "delta_pp": 2.0722536183889364,
        "ci95": [
          0.007174643538279957,
          0.03510858303746861
        ],
        "ci95_pp": [
          0.7174643538279957,
          3.5108583037468613
        ]
      },
      "f1": {
        "delta": 0.020607455454279222,
        "delta_pp": 2.060745545427922,
        "ci95": [
          0.004983094588069725,
          0.037185212295857084
        ],
        "ci95_pp": [
          0.4983094588069725,
          3.7185212295857086
        ]
      }
    },
    "document_cluster_bootstrap": {
      "draws": 10000,
      "seed": 20260915,
      "cluster": "doc_id",
      "clusters": 135,
      "post_selection_descriptive": true,
      "acc": {
        "delta": 0.020722536183889362,
        "delta_pp": 2.0722536183889364,
        "ci95": [
          0.005684455149377821,
          0.03816082400419746
        ],
        "ci95_pp": [
          0.5684455149377821,
          3.816082400419746
        ]
      },
      "f1": {
        "delta": 0.020607455454279222,
        "delta_pp": 2.060745545427922,
        "ci95": [
          0.003117590476011789,
          0.041216144757617756
        ],
        "ci95_pp": [
          0.3117590476011789,
          4.121614475761776
        ]
      }
    },
    "pseudocode": [
      "if not EMPTY_TEXT_CHANNEL and top1_bge_score >= 0.6046266555786133: route A3",
      "else: route A0"
    ]
  },
  "recommended_next_milestone": "HYBRID-V1-OPT-2 — ROUTED RUNTIME VALIDATION",
  "acceptance": {
    "1": true,
    "2": true,
    "3": true,
    "4": true,
    "5": true,
    "6": true,
    "7": true,
    "8": true,
    "9": true,
    "10": true,
    "11": true,
    "12": true,
    "13": true,
    "14": true,
    "15": true,
    "16": true,
    "17": true,
    "18": true,
    "19": true,
    "20": true,
    "21": true,
    "22": true,
    "23": true,
    "24": true,
    "25": true,
    "26": true,
    "27": true,
    "28": true,
    "29": true,
    "30": true,
    "31": true,
    "32": true,
    "33": true,
    "34": true,
    "35": true,
    "36": true,
    "37": true,
    "38": true
  }
}
```

STOP.
