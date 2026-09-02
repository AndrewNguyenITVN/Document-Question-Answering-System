# HYBRID-V2-TEXT-P0 Retrieval Headroom Report

Final decision: `TEXT_A3_V2_P0_AUDIT_COMPLETE`

This is a benchmark-tuned, evidence-label-guided retrieval audit. It is not independent confirmation and makes no external generalization claim. HYBRID-V1 remains frozen and unchanged.

The V2 development priority is: (1) union EvidenceHit over frozen C3, (2) union EvidenceRecall, (3) union AllEvidenceRecall, (4) complementary/marginal gold-page recovery beyond C3, and only then (5) standalone Text EvidenceHit.

No retrieval treatment was tested. No dense+sparse, multi-vector, reranking, page balancing, OCR, new chunking, Qwen, OpenAI, evaluator, or quality-outcome analysis was run.

The corpus-oracle values are retrieval ceilings only and are not deployable scores. No answer-span loss or unsupported modality classification is claimed.

```json
{
  "preregistration_commit": "8cdf03d296a30eea4b3b8d93a667131d4a46d70b",
  "baseline": {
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
    }
  },
  "corpus_ceiling": {
    "SampleAnyGoldPageTextCoverage": 0.7541766109785203,
    "SampleAllGoldPagesTextCoverage": 0.7517899761336515,
    "GoldPageInstanceTextCoverage": 0.7118429385687144,
    "C3_UNION_TEXT_CORPUS_ORACLE": {
      "n": 838,
      "EvidenceHit": 0.9474940334128878,
      "EvidenceRecall": 0.9218048161067255,
      "AllEvidenceRecall": 0.9009546539379475
    }
  },
  "dense_raw_rank_curve": [
    {
      "K": 1,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.34009546539379476,
        "EvidenceRecall": 0.2580074658833609,
        "AllEvidenceRecall": 0.19212410501193317
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.7911694510739857,
        "EvidenceRecall": 0.6836718770489653,
        "AllEvidenceRecall": 0.5954653937947494
      }
    },
    {
      "K": 3,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.4880668257756563,
        "EvidenceRecall": 0.4029182730555046,
        "AllEvidenceRecall": 0.3353221957040573
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.8245823389021479,
        "EvidenceRecall": 0.7237099714128352,
        "AllEvidenceRecall": 0.636038186157518
      }
    },
    {
      "K": 5,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.5441527446300716,
        "EvidenceRecall": 0.4648787668179076,
        "AllEvidenceRecall": 0.4021479713603819
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.847255369928401,
        "EvidenceRecall": 0.7525843190222666,
        "AllEvidenceRecall": 0.6670644391408115
      }
    },
    {
      "K": 10,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.6145584725536993,
        "EvidenceRecall": 0.5473770329378922,
        "AllEvidenceRecall": 0.48448687350835323
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.869928400954654,
        "EvidenceRecall": 0.7887099641276253,
        "AllEvidenceRecall": 0.7088305489260143
      }
    },
    {
      "K": 20,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.6861575178997613,
        "EvidenceRecall": 0.645009376065462,
        "AllEvidenceRecall": 0.5966587112171837
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.8997613365155132,
        "EvidenceRecall": 0.8386320123790294,
        "AllEvidenceRecall": 0.7744630071599046
      }
    },
    {
      "K": 50,
      "DenseRaw": {
        "n": 838,
        "EvidenceHit": 0.7386634844868735,
        "EvidenceRecall": 0.7278478614994127,
        "AllEvidenceRecall": 0.7124105011933174
      },
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.9367541766109785,
        "EvidenceRecall": 0.900965326770816,
        "AllEvidenceRecall": 0.8663484486873508
      }
    }
  ],
  "unique_page_rank_curve": [
    {
      "K": 1,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.34009546539379476,
        "EvidenceRecall": 0.2580074658833609,
        "AllEvidenceRecall": 0.19212410501193317
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.7911694510739857,
        "EvidenceRecall": 0.6836718770489653,
        "AllEvidenceRecall": 0.5954653937947494
      }
    },
    {
      "K": 3,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.4964200477326969,
        "EvidenceRecall": 0.410674836301328,
        "AllEvidenceRecall": 0.3436754176610978
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.8269689737470167,
        "EvidenceRecall": 0.726176160752533,
        "AllEvidenceRecall": 0.6384248210023866
      }
    },
    {
      "K": 5,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.5536992840095465,
        "EvidenceRecall": 0.47870136029443894,
        "AllEvidenceRecall": 0.418854415274463
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.847255369928401,
        "EvidenceRecall": 0.7551499514805005,
        "AllEvidenceRecall": 0.6718377088305489
      }
    },
    {
      "K": 10,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.630071599045346,
        "EvidenceRecall": 0.5730360530479864,
        "AllEvidenceRecall": 0.5107398568019093
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.8747016706443914,
        "EvidenceRecall": 0.8011308103193546,
        "AllEvidenceRecall": 0.7231503579952268
      }
    },
    {
      "K": 20,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.7040572792362768,
        "EvidenceRecall": 0.6770579990150397,
        "AllEvidenceRecall": 0.6443914081145584
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.9105011933174224,
        "EvidenceRecall": 0.8603584396245495,
        "AllEvidenceRecall": 0.8102625298329356
      }
    },
    {
      "K": 50,
      "DenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.7458233890214797,
        "EvidenceRecall": 0.741527446300716,
        "AllEvidenceRecall": 0.7350835322195705
      },
      "C3UnionDenseUniquePage": {
        "n": 838,
        "EvidenceHit": 0.9427207637231504,
        "EvidenceRecall": 0.913451594149685,
        "AllEvidenceRecall": 0.8878281622911695
      }
    }
  ],
  "complementary_recovery": [
    {
      "K": 1,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 37,
      "ComplementaryHit_count": 37,
      "ComplementaryHitRate": 0.0441527446300716,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 37,
      "ConditionalComplementaryHitRate": 0.10364145658263306,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.7911694510739857,
        "EvidenceRecall": 0.6836718770489653,
        "AllEvidenceRecall": 0.5954653937947494
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.021479713603818618,
        "EvidenceRecall": 0.022665381555596165,
        "AllEvidenceRecall": 0.021479713603818618
      }
    },
    {
      "K": 3,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 102,
      "ComplementaryHit_count": 96,
      "ComplementaryHitRate": 0.11455847255369929,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 96,
      "ConditionalComplementaryHitRate": 0.2689075630252101,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.8245823389021479,
        "EvidenceRecall": 0.7237099714128352,
        "AllEvidenceRecall": 0.636038186157518
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.054892601431980825,
        "EvidenceRecall": 0.06270347591946612,
        "AllEvidenceRecall": 0.06205250596658718
      }
    },
    {
      "K": 5,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 157,
      "ComplementaryHit_count": 129,
      "ComplementaryHitRate": 0.15393794749403342,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 129,
      "ConditionalComplementaryHitRate": 0.36134453781512604,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.847255369928401,
        "EvidenceRecall": 0.7525843190222666,
        "AllEvidenceRecall": 0.6670644391408115
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.07756563245823389,
        "EvidenceRecall": 0.09157782352889754,
        "AllEvidenceRecall": 0.09307875894988071
      }
    },
    {
      "K": 10,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 241,
      "ComplementaryHit_count": 172,
      "ComplementaryHitRate": 0.2052505966587112,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 172,
      "ConditionalComplementaryHitRate": 0.48179271708683474,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.869928400954654,
        "EvidenceRecall": 0.7887099641276253,
        "AllEvidenceRecall": 0.7088305489260143
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.10023866348448685,
        "EvidenceRecall": 0.1277034686342562,
        "AllEvidenceRecall": 0.1348448687350835
      }
    },
    {
      "K": 20,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 357,
      "ComplementaryHit_count": 218,
      "ComplementaryHitRate": 0.26014319809069214,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 218,
      "ConditionalComplementaryHitRate": 0.6106442577030813,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.8997613365155132,
        "EvidenceRecall": 0.8386320123790294,
        "AllEvidenceRecall": 0.7744630071599046
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.13007159904534604,
        "EvidenceRecall": 0.1776255168856603,
        "AllEvidenceRecall": 0.2004773269689738
      }
    },
    {
      "K": 50,
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 481,
      "ComplementaryHit_count": 264,
      "ComplementaryHitRate": 0.315035799522673,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 264,
      "ConditionalComplementaryHitRate": 0.7394957983193278,
      "C3UnionDenseRaw": {
        "n": 838,
        "EvidenceHit": 0.9367541766109785,
        "EvidenceRecall": 0.900965326770816,
        "AllEvidenceRecall": 0.8663484486873508
      },
      "MARGINAL_UNION_GAIN_OVER_C3": {
        "EvidenceHit": 0.16706443914081137,
        "EvidenceRecall": 0.23995883127744688,
        "AllEvidenceRecall": 0.29236276849642007
      }
    }
  ],
  "failure_decomposition": {
    "F0_NO_USABLE_GOLD_TEXT": {
      "n": 206,
      "percentage": 0.2458233890214797
    },
    "F1_DENSE_CANDIDATE_MISS_AT20": {
      "n": 57,
      "percentage": 0.06801909307875895
    },
    "F2_TOP20_TO_TOP3_RANKING_LOSS": {
      "n": 166,
      "percentage": 0.19809069212410502
    },
    "F3_SELECTION_DEDUP_PACKING_LOSS": {
      "n": 5,
      "percentage": 0.0059665871121718375
    },
    "CURRENT_TEXT_HIT": {
      "n": 404,
      "percentage": 0.4821002386634845
    }
  },
  "F3_causes": {
    "TOKEN_BUDGET_EXCLUSION": {
      "n": 5,
      "percentage_of_F3": 1.0
    }
  },
  "headroom_waterfall": [
    {
      "stage": "usable_gold_text_exists",
      "remaining_n": 632,
      "remaining_percentage_of_838": 0.7541766109785203,
      "lost_at_stage_n": 206,
      "lost_at_stage_percentage_of_838": 0.2458233890214797
    },
    {
      "stage": "gold_reaches_dense_top20",
      "remaining_n": 575,
      "remaining_percentage_of_838": 0.6861575178997613,
      "lost_at_stage_n": 57,
      "lost_at_stage_percentage_of_838": 0.06801909307875895
    },
    {
      "stage": "gold_reaches_raw_top3",
      "remaining_n": 409,
      "remaining_percentage_of_838": 0.4880668257756563,
      "lost_at_stage_n": 166,
      "lost_at_stage_percentage_of_838": 0.19809069212410502
    },
    {
      "stage": "survives_current_selection_packing",
      "remaining_n": 404,
      "remaining_percentage_of_838": 0.4821002386634845,
      "lost_at_stage_n": 5,
      "lost_at_stage_percentage_of_838": 0.0059665871121718375
    }
  ],
  "selection_packing": {
    "schema_version": 1,
    "status": "COMPLETE",
    "frozen_rule_changed": false,
    "accepted_chunks_per_query_distribution": {
      "0": 183,
      "1": 6,
      "2": 118,
      "3": 531
    },
    "accepted_chunks_descriptive": {
      "n": 838,
      "mean": 2.1897374701670644,
      "median": 3.0,
      "p95_nearest_rank": 3,
      "max": 3
    },
    "accepted_text_tokens_descriptive": {
      "n": 838,
      "mean": 684.6527446300717,
      "median": 990.5,
      "p95_nearest_rank": 1024,
      "max": 1024
    },
    "accepted_truncated_item_count": 404,
    "queries_with_accepted_truncation": 401,
    "raw_top3_gold_hit_final_packed_miss_count": 5,
    "gold_page_hit_before_packing": {
      "n": 838,
      "EvidenceHit": 0.4880668257756563,
      "EvidenceRecall": 0.4029182730555046,
      "AllEvidenceRecall": 0.3353221957040573
    },
    "gold_page_hit_after_packing": {
      "n": 838,
      "EvidenceHit": 0.4821002386634845,
      "EvidenceRecall": 0.39734945841747754,
      "AllEvidenceRecall": 0.32935560859188545
    },
    "after_minus_before": {
      "EvidenceHit": -0.005966587112171795,
      "EvidenceRecall": -0.005568814638027053,
      "AllEvidenceRecall": -0.0059665871121718506
    },
    "F3_deterministic_causes": {
      "TOKEN_BUDGET_EXCLUSION": {
        "n": 5,
        "percentage_of_F3": 1.0
      }
    },
    "unsupported_answer_span_loss_claims": 0
  },
  "first_gold_rank": {
    "schema_version": 1,
    "status": "COMPLETE",
    "population": "samples with at least one usable gold page",
    "n": 632,
    "median": 2.0,
    "P75_nearest_rank": 6,
    "P90_nearest_rank": 19,
    "P95_nearest_rank": 31,
    "max": 130,
    "cumulative": {
      "rank_le_1": {
        "n": 285,
        "fraction": 0.4509493670886076
      },
      "rank_le_3": {
        "n": 409,
        "fraction": 0.6471518987341772
      },
      "rank_le_5": {
        "n": 456,
        "fraction": 0.7215189873417721
      },
      "rank_le_10": {
        "n": 515,
        "fraction": 0.814873417721519
      },
      "rank_le_20": {
        "n": 575,
        "fraction": 0.9098101265822784
      },
      "rank_le_50": {
        "n": 619,
        "fraction": 0.9794303797468354
      }
    },
    "rank_gt_50": {
      "n": 13,
      "fraction": 0.020569620253164556
    }
  },
  "page_duplication": {
    "schema_version": 1,
    "status": "COMPLETE",
    "audited_n": 838,
    "rows": [
      {
        "K": 3,
        "mean_unique_pages": 2.178997613365155,
        "median_unique_pages": 3.0,
        "top3_unique_page_distribution": {
          "0": {
            "n": 183,
            "fraction": 0.21837708830548927
          },
          "1": {
            "n": 12,
            "fraction": 0.014319809069212411
          },
          "2": {
            "n": 115,
            "fraction": 0.13723150357995226
          },
          "3": {
            "n": 528,
            "fraction": 0.630071599045346
          }
        }
      },
      {
        "K": 5,
        "mean_unique_pages": 3.5262529832935563,
        "median_unique_pages": 4.0
      },
      {
        "K": 10,
        "mean_unique_pages": 6.658711217183771,
        "median_unique_pages": 8.0
      },
      {
        "K": 20,
        "mean_unique_pages": 12.27326968973747,
        "median_unique_pages": 15.0
      }
    ],
    "samples_unique_page_top3_hits_but_raw_chunk_top3_misses": 7,
    "page_balancing_applied": false
  },
  "BGE_capability": {
    "schema_version": 1,
    "status": "COMPLETE",
    "model": "BAAI/bge-m3",
    "revision": "5617a9f61b028005a4858fdac845db406aefb181",
    "inspection_only": true,
    "interpreter": "b0_bge_m3_test/.venv/Scripts/python.exe",
    "FlagEmbedding": "1.4.2",
    "encode_signature": "(self, sentences: Union[List[str], str], batch_size: Optional[int] = None, max_length: Optional[int] = None, return_dense: Optional[bool] = None, return_sparse: Optional[bool] = None, return_colbert_vecs: Optional[bool] = None, **kwargs: Any) -> Dict[Literal['dense_vecs', 'lexical_weights', 'colbert_vecs'], Union[numpy.ndarray, List[Dict[str, float]], List[numpy.ndarray]]]",
    "init_signature": "(self, model_name_or_path: str, normalize_embeddings: bool = True, use_fp16: bool = True, use_bf16: bool = False, query_instruction_for_retrieval: Optional[str] = None, query_instruction_format: str = '{}{}', devices: Union[str, List[str], NoneType] = None, pooling_method: str = 'cls', trust_remote_code: bool = False, cache_dir: Optional[str] = None, colbert_dim: int = -1, batch_size: int = 256, query_max_length: int = 512, passage_max_length: int = 512, return_dense: bool = True, return_sparse: bool = False, return_colbert_vecs: bool = False, truncate_dim: Optional[int] = None, **kwargs: Any)",
    "sparse_lexical_weights": "SUPPORTED_IN_CURRENT_PINNED_ENVIRONMENT",
    "multi_vector_colbert": "SUPPORTED_IN_CURRENT_PINNED_ENVIRONMENT",
    "model_loaded": false,
    "embeddings_generated": 0,
    "packages_installed_or_upgraded": 0,
    "sparse_calls": 0,
    "multi_vector_calls": 0
  },
  "call_accounting": {
    "schema_version": 1,
    "status": "ZERO_GENERATION_AND_EXTERNAL_CALLS_VERIFIED",
    "OpenAI_calls": 0,
    "GPT_evaluator_calls": 0,
    "Qwen_reader_calls": 0,
    "ColPali_reruns": 0,
    "dense_BGE_query_encodes": 0,
    "document_BGE_embedding_rebuilds": 0,
    "sparse_BGE_calls": 0,
    "multi_vector_BGE_calls": 0,
    "external_payloads": 0,
    "ranking_source": "sufficient frozen persisted full-document rankings"
  },
  "dominant_failure_source": "F0_NO_USABLE_GOLD_TEXT",
  "recommended_next_milestone": "TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY",
  "audit_lock_sha256": "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"
}
```

Recommended next milestone (not launched): `TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY`

STOP.
