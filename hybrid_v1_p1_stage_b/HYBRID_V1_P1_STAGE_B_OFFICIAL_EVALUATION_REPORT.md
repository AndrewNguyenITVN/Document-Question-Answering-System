# HYBRID-V1-P1 Stage B Official A3 Evaluation

Classification: `HYBRID_V1_QUALITY_GAIN_DIRECTIONAL`

- REUSED_MMLONGBENCH_V1
- POST_SELECTION_HYBRID_EVALUATION
- NOT_INDEPENDENT_CONFIRMATION
- BENCHMARK_FOCUSED_OPTIMIZATION_TRACK
- NO_EXTERNAL_GENERALIZATION_CLAIM

A0 is frozen historical; A3 is frozen Stage-A raw. A1/A2 were not evaluated.

```json
{
  "primary_answerable847": {
    "label": "PRIMARY_ANSWERABLE847",
    "A0": {
      "n": 847,
      "acc": 0.29138278689636626,
      "f1": 0.34834328934540887,
      "precision": 0.43298459737056527,
      "recall": 0.29138278689636626
    },
    "A3": {
      "n": 847,
      "acc": 0.3165004742563651,
      "f1": 0.3710393103046938,
      "precision": 0.44828746102866435,
      "recall": 0.3165004742563651
    },
    "delta": {
      "acc": 0.025117687359998864,
      "f1": 0.022696020959284913,
      "acc_pp": 2.5117687359998864,
      "f1_pp": 2.2696020959284913
    },
    "mcnemar": {
      "n": 847,
      "rescues": 49,
      "regressions": 28,
      "both_correct": 225,
      "both_wrong": 545,
      "discordant": 77,
      "exact_two_sided_p": 0.02203345876482212
    }
  },
  "secondary_full1091": {
    "label": "SECONDARY_FULL1091",
    "A0": {
      "n": 1091,
      "acc": 0.3994511645290765,
      "f1": 0.33532774524622583,
      "precision": 0.39488195280195554,
      "recall": 0.29138278689636626
    },
    "A3": {
      "n": 1091,
      "acc": 0.4171181500413762,
      "f1": 0.35695859080578063,
      "precision": 0.40927618579410885,
      "recall": 0.3165004742563651
    },
    "delta": {
      "acc": 0.017666985512299727,
      "f1": 0.0216308455595548,
      "acc_pp": 1.7666985512299727,
      "f1_pp": 2.1630845559554803
    },
    "mcnemar": {
      "n": 1091,
      "rescues": 63,
      "regressions": 44,
      "both_correct": 398,
      "both_wrong": 586,
      "discordant": 107,
      "exact_two_sided_p": 0.08135304820596587
    }
  },
  "unanswerable244": {
    "label": "UNANSWERABLE244_DIAGNOSTIC",
    "A0": {
      "n": 244,
      "acc": 0.7745901639344263,
      "f1": 0.0,
      "precision": 0.0,
      "recall": 0.0
    },
    "A3": {
      "n": 244,
      "acc": 0.7663934426229508,
      "f1": 0.0,
      "precision": 0.0,
      "recall": 0.0
    },
    "delta": {
      "acc": -0.008196721311475419,
      "f1": 0.0,
      "acc_pp": -0.8196721311475419,
      "f1_pp": 0.0
    },
    "mcnemar": {
      "n": 244,
      "rescues": 14,
      "regressions": 16,
      "both_correct": 173,
      "both_wrong": 41,
      "discordant": 30,
      "exact_two_sided_p": 0.855535551905632
    }
  },
  "paired_bootstrap": {
    "draws": 10000,
    "seed": 20260912,
    "cluster": null,
    "clusters": null,
    "acc": {
      "delta": 0.025117687359998864,
      "delta_pp": 2.5117687359998864,
      "ci95": [
        0.005098046920105237,
        0.045078663943596886
      ],
      "ci95_pp": [
        0.5098046920105237,
        4.507866394359689
      ]
    },
    "f1": {
      "delta": 0.022696020959284913,
      "delta_pp": 2.2696020959284913,
      "ci95": [
        7.25112651634996e-05,
        0.04533127839212009
      ],
      "ci95_pp": [
        0.007251126516349959,
        4.533127839212009
      ]
    }
  },
  "document_cluster_bootstrap": {
    "draws": 10000,
    "seed": 20260913,
    "cluster": "doc_id",
    "clusters": 135,
    "acc": {
      "delta": 0.025117687359998864,
      "delta_pp": 2.5117687359998864,
      "ci95": [
        0.0032221191747311972,
        0.047469664311096116
      ],
      "ci95_pp": [
        0.3222119174731197,
        4.746966431109612
      ]
    },
    "f1": {
      "delta": 0.022696020959284913,
      "delta_pp": 2.2696020959284913,
      "ci95": [
        -0.002394875588955847,
        0.04852941088566248
      ],
      "ci95_pp": [
        -0.2394875588955847,
        4.852941088566248
      ]
    }
  },
  "mcnemar": {
    "n": 847,
    "rescues": 49,
    "regressions": 28,
    "both_correct": 225,
    "both_wrong": 545,
    "discordant": 77,
    "exact_two_sided_p": 0.02203345876482212
  },
  "support_groups_descriptive": {
    "NEW_PAGE_TEXT_SUPPORT": {
      "label": "NEW_PAGE_TEXT_SUPPORT",
      "A0": {
        "n": 560,
        "acc": 0.2803175284052779,
        "f1": 0.3434963148948701,
        "precision": 0.44344015792925323,
        "recall": 0.2803175284052779
      },
      "A3": {
        "n": 560,
        "acc": 0.3141569789652137,
        "f1": 0.3751128107047328,
        "precision": 0.46541774661513147,
        "recall": 0.3141569789652137
      },
      "delta": {
        "acc": 0.03383945055993581,
        "f1": 0.0316164958098627,
        "acc_pp": 3.383945055993581,
        "f1_pp": 3.16164958098627
      },
      "mcnemar": {
        "n": 560,
        "rescues": 38,
        "regressions": 19,
        "both_correct": 142,
        "both_wrong": 361,
        "discordant": 57,
        "exact_two_sided_p": 0.01634810389737615
      },
      "descriptive_only": true
    },
    "SAME_PAGE_TEXT_SUPPORT": {
      "label": "SAME_PAGE_TEXT_SUPPORT",
      "A0": {
        "n": 102,
        "acc": 0.22743751868587758,
        "f1": 0.2651271646395373,
        "precision": 0.31778940967067826,
        "recall": 0.22743751868587758
      },
      "A3": {
        "n": 102,
        "acc": 0.2771463732551844,
        "f1": 0.31585396728523807,
        "precision": 0.3671289619744001,
        "recall": 0.2771463732551844
      },
      "delta": {
        "acc": 0.04970885456930679,
        "f1": 0.050726802645700786,
        "acc_pp": 4.970885456930679,
        "f1_pp": 5.072680264570079
      },
      "mcnemar": {
        "n": 102,
        "rescues": 9,
        "regressions": 4,
        "both_correct": 20,
        "both_wrong": 69,
        "discordant": 13,
        "exact_two_sided_p": 0.266845703125
      },
      "descriptive_only": true
    },
    "EMPTY_TEXT_CHANNEL": {
      "label": "EMPTY_TEXT_CHANNEL",
      "A0": {
        "n": 185,
        "acc": 0.3601339334503086,
        "f1": 0.4062486444408969,
        "precision": 0.46590753628186776,
        "recall": 0.3601339334503086
      },
      "A3": {
        "n": 185,
        "acc": 0.34529223460860975,
        "f1": 0.3895064841621513,
        "precision": 0.44670673708106856,
        "recall": 0.34529223460860975
      },
      "delta": {
        "acc": -0.014841698841698836,
        "f1": -0.016742160278745644,
        "acc_pp": -1.4841698841698836,
        "f1_pp": -1.6742160278745644
      },
      "mcnemar": {
        "n": 185,
        "rescues": 2,
        "regressions": 5,
        "both_correct": 63,
        "both_wrong": 115,
        "discordant": 7,
        "exact_two_sided_p": 0.453125
      },
      "descriptive_only": true
    }
  },
  "token_ceiling_descriptive": {
    "A3_TOKEN_CEILING_HIT": {
      "label": "A3_TOKEN_CEILING_HIT",
      "A0": {
        "n": 78,
        "acc": 0.1971747388414055,
        "f1": 0.24412110523221636,
        "precision": 0.3204089506172839,
        "recall": 0.1971747388414055
      },
      "A3": {
        "n": 78,
        "acc": 0.24469263180639586,
        "f1": 0.268817257477449,
        "precision": 0.29821914501404495,
        "recall": 0.24469263180639586
      },
      "delta": {
        "acc": 0.04751789296499037,
        "f1": 0.02469615224523264,
        "acc_pp": 4.751789296499037,
        "f1_pp": 2.469615224523264
      },
      "mcnemar": {
        "n": 78,
        "rescues": 10,
        "regressions": 6,
        "both_correct": 10,
        "both_wrong": 52,
        "discordant": 16,
        "exact_two_sided_p": 0.454498291015625
      },
      "descriptive_only": true
    },
    "A3_NO_TOKEN_CEILING_HIT": {
      "label": "A3_NO_TOKEN_CEILING_HIT",
      "A0": {
        "n": 769,
        "acc": 0.3009383496379618,
        "f1": 0.35851524534716134,
        "precision": 0.44333638098006245,
        "recall": 0.3009383496379618
      },
      "A3": {
        "n": 769,
        "acc": 0.3237839745308744,
        "f1": 0.3821793958775785,
        "precision": 0.46627317680569735,
        "recall": 0.3237839745308744
      },
      "delta": {
        "acc": 0.022845624892912586,
        "f1": 0.02366415053041715,
        "acc_pp": 2.2845624892912584,
        "f1_pp": 2.366415053041715
      },
      "mcnemar": {
        "n": 769,
        "rescues": 39,
        "regressions": 22,
        "both_correct": 215,
        "both_wrong": 493,
        "discordant": 61,
        "exact_two_sided_p": 0.03961701489849968
      },
      "descriptive_only": true
    }
  },
  "evidence_diagnostics": {
    "status": "PASS",
    "audited_answerable_n": 838,
    "visual_C3": {
      "n": 838,
      "EvidenceHit": 0.7696897374701671,
      "EvidenceRecall": 0.6610064954933691,
      "AllEvidenceRecall": 0.5739856801909308
    },
    "text_A3": {
      "n": 838,
      "EvidenceHit": 0.4821002386634845,
      "EvidenceRecall": 0.39734945841747754,
      "AllEvidenceRecall": 0.32935560859188545
    },
    "union": {
      "n": 838,
      "EvidenceHit": 0.8221957040572793,
      "EvidenceRecall": 0.7211244503308943,
      "AllEvidenceRecall": 0.6336515513126492
    },
    "A3_NEW_GOLD_PAGE_SUPPORT": {
      "label": "A3_NEW_GOLD_PAGE_SUPPORT",
      "A0": {
        "n": 92,
        "acc": 0.0625,
        "f1": 0.08518518518518518,
        "precision": 0.13372093023255813,
        "recall": 0.0625
      },
      "A3": {
        "n": 92,
        "acc": 0.15874505928853755,
        "f1": 0.1987012987012987,
        "precision": 0.26553719008264465,
        "recall": 0.15874505928853755
      },
      "delta": {
        "acc": 0.09624505928853755,
        "f1": 0.11351611351611353,
        "acc_pp": 9.624505928853754,
        "f1_pp": 11.351611351611353
      },
      "mcnemar": {
        "n": 92,
        "rescues": 9,
        "regressions": 0,
        "both_correct": 6,
        "both_wrong": 77,
        "discordant": 9,
        "exact_two_sided_p": 0.00390625
      }
    }
  },
  "engineering": {
    "evaluator": {
      "unique_payloads": 1091,
      "total_attempts": 1257,
      "transport_retries": 166,
      "successful": 1091,
      "failures": 166,
      "usage": {
        "prompt_tokens": 849696,
        "completion_tokens": 15523,
        "total_tokens": 865219
      }
    },
    "A0": {
      "mean_e2e_ms": 2148.64912923923,
      "p95_e2e_ms": 3064.2,
      "peak_cuda_allocated_mb": 6911.63
    },
    "A3": {
      "mean_e2e_ms": 3900.128139321723,
      "p95_e2e_ms": 8560.82,
      "peak_cuda_allocated_mb": 8395.24,
      "oom": 0,
      "cpu_offload": false,
      "token_ceiling_hits": 93,
      "incomplete_outputs": 93
    },
    "latency_delta_ms": 1751.479010082493,
    "deployment_mean_e2e_gate_ms": 3000,
    "deployment_gate": "FAIL_CURRENT_A3"
  },
  "deviations": {
    "status": "TRANSPORT_RETRIES_ONLY",
    "transport_retries": 166,
    "quality_retries": 0,
    "manual_edits": 0,
    "local_proxy_used": false
  }
}
```

Unanswerable F1 is a known benchmark aggregation artifact; unanswerable ACC alone is not evidence of an answerability detector.

Deployment gate: `FAIL_CURRENT_A3`. Quality and deployment decisions remain separate.

STOP.
