# HYBRID-V2-TEXT-P1A Dense + Sparse Retrieval Report

Final decision: `TEXT_A3_V2_P1A_DENSE_SPARSE_NO_MEANINGFUL_GAIN`

- MMLONGBENCH_BENCHMARK_TUNED
- POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION
- EVIDENCE_LABEL_GUIDED_RETRIEVAL_DEVELOPMENT
- NOT_INDEPENDENT_CONFIRMATION
- NO_EXTERNAL_GENERALIZATION_CLAIM

Retrieval-only evidence-label-guided development. Dense and sparse rankings are document-local. Dense20 union Sparse20 is candidate-oracle only. Reader-equivalent evidence remains top3 with the exact 1024-token packing; no reader call was made.

No QA outcomes, ACC, F1, multi-vector, OCR, cross-encoder, or additional RRF weights were used.

```json
{
  "preregistration_commit": "f5ec6850c875de423a3f99b027f2c7939e57492f",
  "sparse_cache_raw_lock_commit": "f27dc21c4db655b08d41b5c9a355b0fe75cf281d",
  "baseline": {
    "current_text": {
      "EvidenceHit": 0.4821002386634845,
      "EvidenceRecall": 0.39734945841747754,
      "AllEvidenceRecall": 0.32935560859188545
    },
    "current_union": {
      "EvidenceHit": 0.8221957040572793,
      "EvidenceRecall": 0.7211244503308943,
      "AllEvidenceRecall": 0.6336515513126492
    },
    "current_complementarity": {
      "count": 92,
      "rate": 0.10978520286396182,
      "conditional_n": 357,
      "conditional_rate": 0.25770308123249297,
      "new_gold_pages": 98
    },
    "dense_hit_at3": 0.4880668257756563,
    "dense_hit_at20": 0.6861575178997613
  },
  "sparse_curve": [
    {
      "K": 1,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.14558472553699284,
        "EvidenceRecall": 0.10268867965765341,
        "AllEvidenceRecall": 0.07279236276849642
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.7899761336515513,
        "EvidenceRecall": 0.6755573185764118,
        "AllEvidenceRecall": 0.5847255369928401
      }
    },
    {
      "K": 3,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.2911694510739857,
        "EvidenceRecall": 0.22729746387264288,
        "AllEvidenceRecall": 0.17780429594272076
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.8102625298329356,
        "EvidenceRecall": 0.7044407362724787,
        "AllEvidenceRecall": 0.6145584725536993
      }
    },
    {
      "K": 5,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.373508353221957,
        "EvidenceRecall": 0.2986254994011557,
        "AllEvidenceRecall": 0.2386634844868735
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.8281622911694511,
        "EvidenceRecall": 0.7255178691634538,
        "AllEvidenceRecall": 0.6324582338902148
      }
    },
    {
      "K": 10,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.4809069212410501,
        "EvidenceRecall": 0.40154235184068104,
        "AllEvidenceRecall": 0.32935560859188545
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.8532219570405728,
        "EvidenceRecall": 0.761557803771408,
        "AllEvidenceRecall": 0.6706443914081146
      }
    },
    {
      "K": 20,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.594272076372315,
        "EvidenceRecall": 0.5428823132582082,
        "AllEvidenceRecall": 0.48448687350835323
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.883054892601432,
        "EvidenceRecall": 0.813891584416644,
        "AllEvidenceRecall": 0.7398568019093079
      }
    },
    {
      "K": 50,
      "SparseOnly": {
        "n": 838,
        "EvidenceHit": 0.6873508353221957,
        "EvidenceRecall": 0.6696537485320303,
        "AllEvidenceRecall": 0.6479713603818615
      },
      "C3UnionSparse": {
        "n": 838,
        "EvidenceHit": 0.9081145584725537,
        "EvidenceRecall": 0.8668364484891932,
        "AllEvidenceRecall": 0.8257756563245824
      }
    }
  ],
  "F1_rescue": {
    "schema_version": 1,
    "status": "COMPLETE",
    "F1_n": 57,
    "rows": [
      {
        "K": 3,
        "SPARSE_HIT": 10,
        "rescue_rate": 0.17543859649122806
      },
      {
        "K": 5,
        "SPARSE_HIT": 12,
        "rescue_rate": 0.21052631578947367
      },
      {
        "K": 10,
        "SPARSE_HIT": 16,
        "rescue_rate": 0.2807017543859649
      },
      {
        "K": 20,
        "SPARSE_HIT": 24,
        "rescue_rate": 0.42105263157894735
      },
      {
        "K": 50,
        "SPARSE_HIT": 41,
        "rescue_rate": 0.7192982456140351
      }
    ],
    "F1_RESCUED_BY_SPARSE_AT20": 24,
    "F1_sparse_at20_rescue_rate": 0.42105263157894735
  },
  "candidate_oracle": {
    "schema_version": 1,
    "status": "CANDIDATE_ORACLE_ONLY_NOT_READER_INPUT",
    "audited_n": 838,
    "input_candidate_rows": 25590,
    "sample_aggregated_unique_chunk_count": 18979,
    "sample_aggregated_unique_page_count": 14369,
    "global_unique_chunk_id_count": 5409,
    "Dense20": {
      "n": 838,
      "EvidenceHit": 0.6861575178997613,
      "EvidenceRecall": 0.645009376065462,
      "AllEvidenceRecall": 0.5966587112171837
    },
    "Dense20UnionSparse20": {
      "n": 838,
      "EvidenceHit": 0.7147971360381862,
      "EvidenceRecall": 0.686987157631549,
      "AllEvidenceRecall": 0.6515513126491647
    },
    "delta_vs_Dense20": {
      "EvidenceHit": 0.02863961813842486,
      "EvidenceRecall": 0.041977781566087,
      "AllEvidenceRecall": 0.054892601431980936
    },
    "C3UnionDense20UnionSparse20": {
      "n": 838,
      "EvidenceHit": 0.9200477326968973,
      "EvidenceRecall": 0.8713019180501281,
      "AllEvidenceRecall": 0.8210023866348448
    },
    "reader_receives_candidates": false
  },
  "sparse_exclusive": {
    "schema_version": 1,
    "status": "COMPLETE",
    "K": 20,
    "sparse_exclusive_sample_hit_count": 65,
    "sparse_exclusive_gold_page_instance_count": 85,
    "SPARSE_EXCLUSIVE_NEW_GOLD_BEYOND_C3": 71
  },
  "raw_top3": {
    "D0": {
      "Text": {
        "n": 838,
        "EvidenceHit": 0.4880668257756563,
        "EvidenceRecall": 0.4029182730555046,
        "AllEvidenceRecall": 0.3353221957040573
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8245823389021479,
        "EvidenceRecall": 0.7237099714128352,
        "AllEvidenceRecall": 0.636038186157518
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 102,
        "ComplementaryHit_count": 96,
        "ComplementaryHitRate": 0.11455847255369929,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 96,
        "ConditionalComplementaryHitRate": 0.2689075630252101
      }
    },
    "S0": {
      "Text": {
        "n": 838,
        "EvidenceHit": 0.2911694510739857,
        "EvidenceRecall": 0.22729746387264288,
        "AllEvidenceRecall": 0.17780429594272076
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8102625298329356,
        "EvidenceRecall": 0.7044407362724787,
        "AllEvidenceRecall": 0.6145584725536993
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 76,
        "ComplementaryHit_count": 63,
        "ComplementaryHitRate": 0.07517899761336516,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 63,
        "ConditionalComplementaryHitRate": 0.17647058823529413
      }
    },
    "H1": {
      "Text": {
        "n": 838,
        "EvidenceHit": 0.47494033412887826,
        "EvidenceRecall": 0.3923091129236714,
        "AllEvidenceRecall": 0.3305489260143198
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8269689737470167,
        "EvidenceRecall": 0.7283837979840365,
        "AllEvidenceRecall": 0.6431980906921241
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 109,
        "ComplementaryHit_count": 97,
        "ComplementaryHitRate": 0.11575178997613365,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 97,
        "ConditionalComplementaryHitRate": 0.27170868347338933
      }
    },
    "H2": {
      "Text": {
        "n": 838,
        "EvidenceHit": 0.4236276849642005,
        "EvidenceRecall": 0.3439939634748704,
        "AllEvidenceRecall": 0.27923627684964203
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8221957040572793,
        "EvidenceRecall": 0.7214369858462937,
        "AllEvidenceRecall": 0.6336515513126492
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 98,
        "ComplementaryHit_count": 86,
        "ComplementaryHitRate": 0.1026252983293556,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 86,
        "ConditionalComplementaryHitRate": 0.24089635854341737
      }
    },
    "H3": {
      "Text": {
        "n": 838,
        "EvidenceHit": 0.3723150357995227,
        "EvidenceRecall": 0.29647239196761865,
        "AllEvidenceRecall": 0.23747016706443913
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8221957040572793,
        "EvidenceRecall": 0.7155309388304617,
        "AllEvidenceRecall": 0.6229116945107399
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 91,
        "ComplementaryHit_count": 78,
        "ComplementaryHitRate": 0.09307875894988067,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 78,
        "ConditionalComplementaryHitRate": 0.2184873949579832
      }
    }
  },
  "packed_policies": {
    "D0": {
      "weights": {
        "dense": 1.0,
        "sparse": 0.0,
        "kind": "DENSE_ONLY"
      },
      "Text": {
        "n": 838,
        "EvidenceHit": 0.4821002386634845,
        "EvidenceRecall": 0.39734945841747754,
        "AllEvidenceRecall": 0.32935560859188545
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8221957040572793,
        "EvidenceRecall": 0.7211244503308943,
        "AllEvidenceRecall": 0.6336515513126492
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 98,
        "ComplementaryHit_count": 92,
        "ComplementaryHitRate": 0.10978520286396182,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 92,
        "ConditionalComplementaryHitRate": 0.25770308123249297
      },
      "PackingLoss": {
        "EvidenceHit": -0.005966587112171795,
        "EvidenceRecall": -0.005568814638027053,
        "AllEvidenceRecall": -0.0059665871121718506
      },
      "raw_top3_hit_final_packed_miss_count": 5
    },
    "S0": {
      "weights": {
        "dense": 0.0,
        "sparse": 1.0,
        "kind": "SPARSE_ONLY"
      },
      "Text": {
        "n": 838,
        "EvidenceHit": 0.2863961813842482,
        "EvidenceRecall": 0.22252419418290542,
        "AllEvidenceRecall": 0.1730310262529833
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8090692124105012,
        "EvidenceRecall": 0.7032474188500444,
        "AllEvidenceRecall": 0.6133651551312649
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 75,
        "ComplementaryHit_count": 62,
        "ComplementaryHitRate": 0.07398568019093078,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 62,
        "ConditionalComplementaryHitRate": 0.17366946778711484
      },
      "PackingLoss": {
        "EvidenceHit": -0.004773269689737458,
        "EvidenceRecall": -0.004773269689737458,
        "AllEvidenceRecall": -0.004773269689737458
      },
      "raw_top3_hit_final_packed_miss_count": 4
    },
    "H1": {
      "weights": {
        "dense": 0.75,
        "sparse": 0.25,
        "kind": "WEIGHTED_RRF"
      },
      "Text": {
        "n": 838,
        "EvidenceHit": 0.4665871121718377,
        "EvidenceRecall": 0.3858055329714041,
        "AllEvidenceRecall": 0.32577565632458233
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8233890214797136,
        "EvidenceRecall": 0.724266852876638,
        "AllEvidenceRecall": 0.639618138424821
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 102,
        "ComplementaryHit_count": 92,
        "ComplementaryHitRate": 0.10978520286396182,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 92,
        "ConditionalComplementaryHitRate": 0.25770308123249297
      },
      "PackingLoss": {
        "EvidenceHit": -0.00835322195704058,
        "EvidenceRecall": -0.006503579952267302,
        "AllEvidenceRecall": -0.004773269689737458
      },
      "raw_top3_hit_final_packed_miss_count": 7
    },
    "H2": {
      "weights": {
        "dense": 0.5,
        "sparse": 0.5,
        "kind": "WEIGHTED_RRF"
      },
      "Text": {
        "n": 838,
        "EvidenceHit": 0.418854415274463,
        "EvidenceRecall": 0.33802737636269853,
        "AllEvidenceRecall": 0.2720763723150358
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8210023866348448,
        "EvidenceRecall": 0.7202436684238593,
        "AllEvidenceRecall": 0.6324582338902148
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 97,
        "ComplementaryHit_count": 85,
        "ComplementaryHitRate": 0.10143198090692124,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 85,
        "ConditionalComplementaryHitRate": 0.23809523809523808
      },
      "PackingLoss": {
        "EvidenceHit": -0.004773269689737514,
        "EvidenceRecall": -0.0059665871121718506,
        "AllEvidenceRecall": -0.007159904534606243
      },
      "raw_top3_hit_final_packed_miss_count": 4
    },
    "H3": {
      "weights": {
        "dense": 0.25,
        "sparse": 0.75,
        "kind": "WEIGHTED_RRF"
      },
      "Text": {
        "n": 838,
        "EvidenceHit": 0.36634844868735084,
        "EvidenceRecall": 0.2915002360408088,
        "AllEvidenceRecall": 0.23269689737470167
      },
      "C3Union": {
        "n": 838,
        "EvidenceHit": 0.8198090692124105,
        "EvidenceRecall": 0.7141387351709549,
        "AllEvidenceRecall": 0.6217183770883055
      },
      "Complementarity": {
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 89,
        "ComplementaryHit_count": 76,
        "ComplementaryHitRate": 0.09069212410501193,
        "conditional_population_n": 357,
        "ConditionalComplementaryHit_count": 76,
        "ConditionalComplementaryHitRate": 0.21288515406162464
      },
      "PackingLoss": {
        "EvidenceHit": -0.0059665871121718506,
        "EvidenceRecall": -0.004972155926809829,
        "AllEvidenceRecall": -0.004773269689737458
      },
      "raw_top3_hit_final_packed_miss_count": 5
    }
  },
  "selection": {
    "schema_version": 1,
    "status": "COMPLETE",
    "eligibility": {
      "S0": {
        "eligible": false,
        "checks": {
          "A_union_hit_delta_ge_2pp": false,
          "B_union_recall_delta_ge_2pp": false,
          "C_union_all_recall_delta_ge_2pp": false,
          "D_complementary_hit_delta_ge_2pp": false,
          "E_text_hit_not_below_minus_1pp": false,
          "F_no_unsupported_mutation": true
        }
      },
      "H1": {
        "eligible": false,
        "checks": {
          "A_union_hit_delta_ge_2pp": false,
          "B_union_recall_delta_ge_2pp": false,
          "C_union_all_recall_delta_ge_2pp": false,
          "D_complementary_hit_delta_ge_2pp": false,
          "E_text_hit_not_below_minus_1pp": false,
          "F_no_unsupported_mutation": true
        }
      },
      "H2": {
        "eligible": false,
        "checks": {
          "A_union_hit_delta_ge_2pp": false,
          "B_union_recall_delta_ge_2pp": false,
          "C_union_all_recall_delta_ge_2pp": false,
          "D_complementary_hit_delta_ge_2pp": false,
          "E_text_hit_not_below_minus_1pp": false,
          "F_no_unsupported_mutation": true
        }
      },
      "H3": {
        "eligible": false,
        "checks": {
          "A_union_hit_delta_ge_2pp": false,
          "B_union_recall_delta_ge_2pp": false,
          "C_union_all_recall_delta_ge_2pp": false,
          "D_complementary_hit_delta_ge_2pp": false,
          "E_text_hit_not_below_minus_1pp": false,
          "F_no_unsupported_mutation": true
        }
      }
    },
    "eligible_policies": [],
    "winner": null,
    "winner_weights": null,
    "descriptive_leader_not_selected_if_ineligible": "H1",
    "exact_final_decision": "TEXT_A3_V2_P1A_DENSE_SPARSE_NO_MEANINGFUL_GAIN",
    "interpretation": "SPARSE_SIGNAL_EXISTS_BUT_TOP3_FUSION_INSUFFICIENT",
    "recommended_next_milestone": "TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY",
    "auto_launched": false
  },
  "engineering": {
    "schema_version": 1,
    "status": "COMPLETE",
    "one_time_passage_sparse_encoding_seconds": 279.2070442000004,
    "query_sparse_encode_ms": {
      "n": 838,
      "mean": 19.013689618146937,
      "median": 18.02365000185091,
      "P95_nearest_rank": 23.19060000081663,
      "max": 31.96369999932358
    },
    "document_local_sparse_scoring_ms": {
      "n": 838,
      "mean": 0.08540811455501705,
      "median": 0.049000000217347406,
      "P95_nearest_rank": 0.3007000013894867,
      "max": 2.3332999990088865
    },
    "RRF_family_H1_H2_H3_fusion_ms": {
      "n": 838,
      "mean": 0.10836885445826962,
      "median": 0.05855000017618295,
      "P95_nearest_rank": 0.37739999970654026,
      "max": 1.8119000014849007
    },
    "RRF_per_policy_ms": {
      "H1": {
        "n": 838,
        "mean": 0.03638699284049256,
        "median": 0.019499999325489625,
        "P95_nearest_rank": 0.1260999997612089,
        "max": 0.6439999997382984
      },
      "H2": {
        "n": 838,
        "mean": 0.03632303099110467,
        "median": 0.01889999839477241,
        "P95_nearest_rank": 0.12479999713832512,
        "max": 0.8190999978978653
      },
      "H3": {
        "n": 838,
        "mean": 0.035078520251907296,
        "median": 0.018849999833037145,
        "P95_nearest_rank": 0.11979999908362515,
        "max": 0.6241999981284607
      }
    },
    "total_new_query_side_sparse_plus_fusion_overhead_ms": {
      "n": 838,
      "mean": 19.207466587160226,
      "median": 18.213950001154444,
      "P95_nearest_rank": 23.40330000515678,
      "max": 32.623299997794675
    },
    "model_load_excluded": true,
    "CUDA_peak_allocated_mb": 1139.19677734375,
    "CUDA_peak_reserved_mb": 1170.0,
    "OOM": 0,
    "CPU_offload": false,
    "deployment_PASS_claimed": false
  },
  "storage": {
    "schema_version": 1,
    "status": "COMPLETE",
    "all_corpus_chunks": 8214,
    "passage_sparse_cache_bytes": 27726137,
    "query_sparse_cache_bytes": 567908,
    "total_sparse_cache_bytes": 28294045,
    "passage_sparse_cache_sha256": "63246dae6f450da74802088142fedbdc8c93e32d17910889aa02cb6e95cbbb49",
    "query_sparse_cache_sha256": "81463aeb2b7132f6e6d3aef197ffddc48dbbd401ab139be637d6858d975c5589",
    "aggregate_sparse_cache_sha256": "0744d4003492a3d6fdb92e4fa12f92b83074f4bb4e839c36c80e0e7e8ad6662c",
    "passage_nonzero_lexical_entries": {
      "mean": 142.6417092768444,
      "median": 139.0,
      "P95_nearest_rank": 259,
      "max": 376
    },
    "P1C_projected_multivector_storage_GiB_comparator": 11.15,
    "quality_result_unchanged_by_storage": true
  },
  "calls": {
    "schema_version": 1,
    "status": "COMPLETE",
    "OpenAI_calls": 0,
    "GPT_evaluator_calls": 0,
    "Qwen_reader_calls": 0,
    "ColPali_reruns": 0,
    "multi_vector_calls": 0,
    "dense_document_embedding_rebuilds": 0,
    "sparse_passage_encodes": 8214,
    "sparse_query_encodes": 838,
    "sparse_scoring_pair_operations": 52063,
    "RRF_chunk_policy_score_operations": 156189,
    "failed_encodes": 0,
    "retry_count": 0,
    "re_encodes": 0,
    "external_payloads": 0
  },
  "deviations": {
    "schema_version": 1,
    "status": "NO_DEVIATIONS",
    "count": 0,
    "items": [],
    "quality_retries": 0,
    "unsupported_mutations": 0
  },
  "result_lock_sha256": "6518a81527176d09c428112d1068ca35a4ac09fdbc500b9f65814f754d0ae966"
}
```

Recommended next milestone (not launched): `TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY`

STOP.
