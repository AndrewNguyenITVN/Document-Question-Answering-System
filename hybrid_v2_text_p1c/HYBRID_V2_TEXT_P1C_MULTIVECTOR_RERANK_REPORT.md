# HYBRID-V2-TEXT-P1C Multi-Vector Rerank Report

Final decision: `TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN`

- MMLONGBENCH_BENCHMARK_TUNED
- POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION
- EVIDENCE_LABEL_GUIDED_RETRIEVAL_DEVELOPMENT
- NOT_INDEPENDENT_CONFIRMATION
- NO_EXTERNAL_GENERALIZATION_CLAIM

This retrieval-only benchmark development study uses the frozen dense top20 solely as a candidate pool. Multi-vector reranking outputs best top3; exact existing 1024-token packing is replayed; no reader receives top20 and no Qwen/OpenAI/GPT call is made.

No ACC/F1 or QA-answer outcome was used. V1 and P0 remain frozen.

```json
{
  "preregistration_commit": "b11ef02336f1309e5325b0990edceed79aa42a80",
  "frozen_baseline": {
    "raw_dense_top3": {
      "EvidenceHit": 0.4880668257756563,
      "EvidenceRecall": 0.4029182730555046,
      "AllEvidenceRecall": 0.3353221957040573
    },
    "raw_dense_top20_hit": 0.6861575178997613,
    "current_final_text": {
      "EvidenceHit": 0.4821002386634845,
      "EvidenceRecall": 0.39734945841747754,
      "AllEvidenceRecall": 0.32935560859188545
    },
    "current_final_union": {
      "EvidenceHit": 0.8221957040572793,
      "EvidenceRecall": 0.7211244503308943,
      "AllEvidenceRecall": 0.6336515513126492
    },
    "failure_counts": {
      "F0_NO_USABLE_GOLD_TEXT": 206,
      "F1_DENSE_CANDIDATE_MISS_AT20": 57,
      "F2_TOP20_TO_TOP3_RANKING_LOSS": 166,
      "F3_SELECTION_DEDUP_PACKING_LOSS": 5,
      "CURRENT_TEXT_HIT": 404
    }
  },
  "raw_top3": {
    "schema_version": 1,
    "status": "COMPLETE",
    "audited_n": 838,
    "frozen_raw_dense_top3": {
      "n": 838,
      "EvidenceHit": 0.4880668257756563,
      "EvidenceRecall": 0.4029182730555046,
      "AllEvidenceRecall": 0.3353221957040573
    },
    "MultiVectorTop3": {
      "n": 838,
      "EvidenceHit": 0.49403341288782815,
      "EvidenceRecall": 0.41325514845801237,
      "AllEvidenceRecall": 0.3496420047732697
    },
    "delta_vs_raw_dense_top3": {
      "EvidenceHit": 0.0059665871121718506,
      "EvidenceRecall": 0.010336875402507772,
      "AllEvidenceRecall": 0.014319809069212375
    },
    "final_K": 3
  },
  "F2_analysis": {
    "schema_version": 1,
    "status": "COMPLETE",
    "F2_n": 166,
    "F2_RESCUED_BY_MULTIVECTOR": 46,
    "F2_rescue_rate": 0.27710843373493976,
    "CURRENT_RAW_TOP3_HIT_LOST_BY_MULTIVECTOR": 41,
    "rerank_evidence_rescues": 46,
    "rerank_evidence_regressions": 41,
    "net_hit_change": 5,
    "HEADROOM_CAPTURE_RATE": 0.030120481927710843,
    "retrieval_only_not_QA_rescues": true
  },
  "rank_movement": {
    "schema_version": 1,
    "status": "COMPLETE",
    "population_dense_top20_contains_gold": 575,
    "before": {
      "n": 575,
      "median": 2,
      "P75_nearest_rank": 4,
      "P90_nearest_rank": 11,
      "P95_nearest_rank": 15,
      "cumulative": {
        "rank_le_1": {
          "n": 285,
          "fraction": 0.4956521739130435
        },
        "rank_le_3": {
          "n": 409,
          "fraction": 0.711304347826087
        },
        "rank_le_5": {
          "n": 456,
          "fraction": 0.7930434782608695
        },
        "rank_le_10": {
          "n": 515,
          "fraction": 0.8956521739130435
        },
        "rank_le_20": {
          "n": 575,
          "fraction": 1.0
        }
      }
    },
    "after": {
      "n": 575,
      "median": 2,
      "P75_nearest_rank": 4,
      "P90_nearest_rank": 10,
      "P95_nearest_rank": 14,
      "cumulative": {
        "rank_le_1": {
          "n": 280,
          "fraction": 0.48695652173913045
        },
        "rank_le_3": {
          "n": 414,
          "fraction": 0.72
        },
        "rank_le_5": {
          "n": 463,
          "fraction": 0.8052173913043478
        },
        "rank_le_10": {
          "n": 528,
          "fraction": 0.9182608695652174
        },
        "rank_le_20": {
          "n": 575,
          "fraction": 1.0
        }
      }
    },
    "rank_change_after_minus_before": {
      "mean": -0.20347826086956522,
      "median": 0
    },
    "gold_rank_improved": 138,
    "gold_rank_unchanged": 297,
    "gold_rank_worsened": 140
  },
  "packed": {
    "schema_version": 1,
    "status": "COMPLETE",
    "final_K": 3,
    "token_cap": 1024,
    "reader_calls": 0,
    "reader_receives_top20": false,
    "current_final_text": {
      "n": 838,
      "EvidenceHit": 0.4821002386634845,
      "EvidenceRecall": 0.39734945841747754,
      "AllEvidenceRecall": 0.32935560859188545
    },
    "MV_PACKED_TEXT": {
      "n": 838,
      "EvidenceHit": 0.4916467780429594,
      "EvidenceRecall": 0.41027185490192647,
      "AllEvidenceRecall": 0.3460620525059666
    },
    "delta_vs_current_final_text": {
      "EvidenceHit": 0.009546539379474916,
      "EvidenceRecall": 0.012922396484448928,
      "AllEvidenceRecall": 0.01670644391408116
    },
    "current_final_C3_union": {
      "n": 838,
      "EvidenceHit": 0.8221957040572793,
      "EvidenceRecall": 0.7211244503308943,
      "AllEvidenceRecall": 0.6336515513126492
    },
    "C3_UNION_MV_PACKED": {
      "n": 838,
      "EvidenceHit": 0.8221957040572793,
      "EvidenceRecall": 0.7232075468948975,
      "AllEvidenceRecall": 0.6336515513126492
    },
    "delta_vs_current_final_C3_union": {
      "EvidenceHit": 0.0,
      "EvidenceRecall": 0.002083096564003184,
      "AllEvidenceRecall": 0.0
    },
    "raw_MV_top3": {
      "n": 838,
      "EvidenceHit": 0.49403341288782815,
      "EvidenceRecall": 0.41325514845801237,
      "AllEvidenceRecall": 0.3496420047732697
    },
    "raw_to_packed_delta": {
      "EvidenceHit": -0.002386634844868729,
      "EvidenceRecall": -0.0029832935560858975,
      "AllEvidenceRecall": -0.003579952267303066
    },
    "raw_top3_hit_final_packed_miss_count": 2,
    "per_sample": [
      {
        "sample_id": "mmlb-0000-6aeab63d84",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0004:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0002:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0016:c0001"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0004:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0002:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0016:c0001"
        ],
        "accepted_pages": [
          3,
          5,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 797
      },
      {
        "sample_id": "mmlb-0001-ff747b3f2e",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0018:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0019:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0018:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0019:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          19,
          20,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0002-2e0634f583",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0009:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0013:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0009:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0013:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          8,
          10,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 535
      },
      {
        "sample_id": "mmlb-0003-0b5599d36a",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0017:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0001:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0022:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0017:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0001:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0022:c0000"
        ],
        "accepted_pages": [
          2,
          18,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 673
      },
      {
        "sample_id": "mmlb-0004-b7ef2aa43d",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0017:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0009:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0017:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0009:c0001",
          "PH_2016.06.08_Economy-Final.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          10,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 406
      },
      {
        "sample_id": "mmlb-0005-35c023a2c5",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0015:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0007:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0015:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0007:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0006-9dac9dbae9",
        "selected_top3_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0011:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0010:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "PH_2016.06.08_Economy-Final.pdf:p0011:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0010:c0000",
          "PH_2016.06.08_Economy-Final.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0007-d05a43a7ad",
        "selected_top3_chunk_ids": [
          "Independents-Report.pdf:p0002:c0000",
          "Independents-Report.pdf:p0020:c0000",
          "Independents-Report.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "Independents-Report.pdf:p0002:c0000",
          "Independents-Report.pdf:p0020:c0000",
          "Independents-Report.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 695
      },
      {
        "sample_id": "mmlb-0010-1ebf48a284",
        "selected_top3_chunk_ids": [
          "Independents-Report.pdf:p0021:c0000",
          "Independents-Report.pdf:p0003:c0000",
          "Independents-Report.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "Independents-Report.pdf:p0021:c0000",
          "Independents-Report.pdf:p0003:c0000",
          "Independents-Report.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          4,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 894
      },
      {
        "sample_id": "mmlb-0011-649b166c3b",
        "selected_top3_chunk_ids": [
          "Independents-Report.pdf:p0021:c0000",
          "Independents-Report.pdf:p0022:c0000",
          "Independents-Report.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "Independents-Report.pdf:p0021:c0000",
          "Independents-Report.pdf:p0022:c0000",
          "Independents-Report.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          17,
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 569
      },
      {
        "sample_id": "mmlb-0012-f36a050b69",
        "selected_top3_chunk_ids": [
          "Independents-Report.pdf:p0022:c0000",
          "Independents-Report.pdf:p0001:c0000",
          "Independents-Report.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "Independents-Report.pdf:p0022:c0000",
          "Independents-Report.pdf:p0001:c0000",
          "Independents-Report.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          2,
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 633
      },
      {
        "sample_id": "mmlb-0013-6f3dcab7b6",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          2,
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 357
      },
      {
        "sample_id": "mmlb-0014-9b30a5cf87",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 302
      },
      {
        "sample_id": "mmlb-0015-ab3ed71984",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 302
      },
      {
        "sample_id": "mmlb-0016-3dcce1765c",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          2,
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 357
      },
      {
        "sample_id": "mmlb-0017-83915a7b3d",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          3,
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 273
      },
      {
        "sample_id": "mmlb-0018-89677401e8",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0001:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          2,
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 357
      },
      {
        "sample_id": "mmlb-0019-fc0cc7c5f9",
        "selected_top3_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0007:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0010:c0000",
          "0e94b4197b10096b1f4c699701570fbf.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 273
      },
      {
        "sample_id": "mmlb-0020-ca87b6805a",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0017:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0017:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          6,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 648
      },
      {
        "sample_id": "mmlb-0021-b36dbabbf2",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0017:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0017:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          6,
          8,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 732
      },
      {
        "sample_id": "mmlb-0022-6625bf3fc0",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          3,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 867
      },
      {
        "sample_id": "mmlb-0023-abbc0ded3c",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0018:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0018:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0014:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          15,
          16,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0024-e695dae371",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0004:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0004:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0025-dd02f11298",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0008:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0008:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          1,
          6,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 538
      },
      {
        "sample_id": "mmlb-0026-7b9ebad4df",
        "selected_top3_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0000:c0000",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0002:c0001",
          "fdac8d1e9ef56519371df7e6532df27d.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          1,
          3,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 687
      },
      {
        "sample_id": "mmlb-0027-5a35d9def9",
        "selected_top3_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0010:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0089:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0010:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0089:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          11,
          18,
          90
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 49
      },
      {
        "sample_id": "mmlb-0028-57192d57ce",
        "selected_top3_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0067:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0002:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0109:c0000"
        ],
        "accepted_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0067:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0002:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0109:c0000"
        ],
        "accepted_pages": [
          3,
          68,
          110
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 49
      },
      {
        "sample_id": "mmlb-0030-443b8c2481",
        "selected_top3_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0081:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0080:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0081:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0080:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          8,
          81,
          82
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 184
      },
      {
        "sample_id": "mmlb-0031-33b830ce57",
        "selected_top3_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0088:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0009:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0088:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0009:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          10,
          89
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 111
      },
      {
        "sample_id": "mmlb-0032-f45638114b",
        "selected_top3_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0055:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0052:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0063:c0000"
        ],
        "accepted_chunk_ids": [
          "52b3137455e7ca4df65021a200aef724.pdf:p0055:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0052:c0000",
          "52b3137455e7ca4df65021a200aef724.pdf:p0063:c0000"
        ],
        "accepted_pages": [
          53,
          56,
          64
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 116
      },
      {
        "sample_id": "mmlb-0033-65342ce908",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0034-963013d91a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0035-9c16a5a561",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0036-b5c22ad487",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0037-ba8a09fd9d",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0039-4738123564",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0041-ebf283e9ae",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0042-9616573694",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0044-90a9219692",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0045-41ffd38061",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0046-07c0967fc0",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0048-f4fc6514c3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0049-3720f9e679",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0050-07ea92d73c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0052-d6f813fa78",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0053-ae23335f75",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0054-ac8ac55444",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0055-f198e69281",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0057-68a8f3ffe5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0058-20edf86a1c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0059-91681e3f7e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0061-80b8e2fe07",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0062-565e015248",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0003:c0000",
          "2310.05634v2.pdf:p0003:c0002",
          "2310.05634v2.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0003:c0000",
          "2310.05634v2.pdf:p0003:c0002",
          "2310.05634v2.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          4,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0063-1a6e0169db",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0022:c0001",
          "2310.05634v2.pdf:p0018:c0001",
          "2310.05634v2.pdf:p0023:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0022:c0001",
          "2310.05634v2.pdf:p0018:c0001",
          "2310.05634v2.pdf:p0023:c0001"
        ],
        "accepted_pages": [
          19,
          23,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 586
      },
      {
        "sample_id": "mmlb-0064-aaddde6b23",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0006:c0000",
          "2310.05634v2.pdf:p0006:c0001",
          "2310.05634v2.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0006:c0000",
          "2310.05634v2.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          7
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0065-23bf9d1eb0",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0006:c0001",
          "2310.05634v2.pdf:p0007:c0001",
          "2310.05634v2.pdf:p0022:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0006:c0001",
          "2310.05634v2.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          7,
          8
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0066-170bd4c1ec",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0011:c0000",
          "2310.05634v2.pdf:p0001:c0002",
          "2310.05634v2.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0011:c0000",
          "2310.05634v2.pdf:p0001:c0002",
          "2310.05634v2.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          2,
          4,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0067-7633fd69d2",
        "selected_top3_chunk_ids": [
          "2310.05634v2.pdf:p0001:c0002",
          "2310.05634v2.pdf:p0005:c0000",
          "2310.05634v2.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.05634v2.pdf:p0001:c0002",
          "2310.05634v2.pdf:p0005:c0000",
          "2310.05634v2.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          2,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0069-d350f4b346",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0017:c0001",
          "2401.18059v1.pdf:p0006:c0000",
          "2401.18059v1.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0017:c0001",
          "2401.18059v1.pdf:p0006:c0000",
          "2401.18059v1.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          7,
          8,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0070-6fe1a2df79",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0005:c0002",
          "2401.18059v1.pdf:p0005:c0001",
          "2401.18059v1.pdf:p0020:c0002"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0005:c0002",
          "2401.18059v1.pdf:p0005:c0001",
          "2401.18059v1.pdf:p0020:c0002"
        ],
        "accepted_pages": [
          6,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 711
      },
      {
        "sample_id": "mmlb-0071-d4eb4ff2d7",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0001:c0002",
          "2401.18059v1.pdf:p0003:c0002",
          "2401.18059v1.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0001:c0002",
          "2401.18059v1.pdf:p0003:c0002",
          "2401.18059v1.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 821
      },
      {
        "sample_id": "mmlb-0072-7d3271407f",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0008:c0000",
          "2401.18059v1.pdf:p0002:c0002",
          "2401.18059v1.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0008:c0000",
          "2401.18059v1.pdf:p0002:c0002",
          "2401.18059v1.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          3,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0074-5212e58f05",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0003:c0000",
          "2401.18059v1.pdf:p0002:c0002",
          "2401.18059v1.pdf:p0015:c0001"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0003:c0000",
          "2401.18059v1.pdf:p0002:c0002",
          "2401.18059v1.pdf:p0015:c0001"
        ],
        "accepted_pages": [
          3,
          4,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 739
      },
      {
        "sample_id": "mmlb-0075-0e62134446",
        "selected_top3_chunk_ids": [
          "2401.18059v1.pdf:p0003:c0002",
          "2401.18059v1.pdf:p0004:c0001",
          "2401.18059v1.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "2401.18059v1.pdf:p0003:c0002",
          "2401.18059v1.pdf:p0004:c0001",
          "2401.18059v1.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 907
      },
      {
        "sample_id": "mmlb-0076-a5d993502f",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0006:c0000",
          "2312.10997v5.pdf:p0018:c0001",
          "2312.10997v5.pdf:p0008:c0003"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0006:c0000",
          "2312.10997v5.pdf:p0018:c0001",
          "2312.10997v5.pdf:p0008:c0003"
        ],
        "accepted_pages": [
          7,
          9,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0077-9ba16472c1",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0007:c0003",
          "2312.10997v5.pdf:p0010:c0000",
          "2312.10997v5.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0007:c0003",
          "2312.10997v5.pdf:p0010:c0000",
          "2312.10997v5.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          8,
          11,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 925
      },
      {
        "sample_id": "mmlb-0078-66675e1e83",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0007:c0000",
          "2312.10997v5.pdf:p0009:c0003",
          "2312.10997v5.pdf:p0019:c0004"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0007:c0000",
          "2312.10997v5.pdf:p0009:c0003",
          "2312.10997v5.pdf:p0019:c0004"
        ],
        "accepted_pages": [
          8,
          10,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0080-821018239d",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0012:c0000",
          "2312.10997v5.pdf:p0007:c0002",
          "2312.10997v5.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0012:c0000",
          "2312.10997v5.pdf:p0007:c0002",
          "2312.10997v5.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          8,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0081-c63f84f822",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0001:c0001",
          "2312.10997v5.pdf:p0010:c0000",
          "2312.10997v5.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0001:c0001",
          "2312.10997v5.pdf:p0010:c0000",
          "2312.10997v5.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0082-d76d45a963",
        "selected_top3_chunk_ids": [
          "2312.10997v5.pdf:p0009:c0000",
          "2312.10997v5.pdf:p0008:c0001",
          "2312.10997v5.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.10997v5.pdf:p0009:c0000",
          "2312.10997v5.pdf:p0008:c0001",
          "2312.10997v5.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0083-e73f9774a4",
        "selected_top3_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0037:c0000",
          "honor_watch_gs_pro.pdf:p0040:c0000",
          "honor_watch_gs_pro.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0037:c0000",
          "honor_watch_gs_pro.pdf:p0040:c0000",
          "honor_watch_gs_pro.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          14,
          38,
          41
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 827
      },
      {
        "sample_id": "mmlb-0084-af11087e51",
        "selected_top3_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0018:c0001",
          "honor_watch_gs_pro.pdf:p0026:c0001",
          "honor_watch_gs_pro.pdf:p0022:c0000"
        ],
        "accepted_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0018:c0001",
          "honor_watch_gs_pro.pdf:p0026:c0001",
          "honor_watch_gs_pro.pdf:p0022:c0000"
        ],
        "accepted_pages": [
          19,
          23,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 698
      },
      {
        "sample_id": "mmlb-0085-7a250d8096",
        "selected_top3_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0015:c0000",
          "honor_watch_gs_pro.pdf:p0010:c0000",
          "honor_watch_gs_pro.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0015:c0000",
          "honor_watch_gs_pro.pdf:p0010:c0000",
          "honor_watch_gs_pro.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          11,
          14,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 909
      },
      {
        "sample_id": "mmlb-0087-95f032b355",
        "selected_top3_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0017:c0000",
          "honor_watch_gs_pro.pdf:p0018:c0000",
          "honor_watch_gs_pro.pdf:p0018:c0001"
        ],
        "accepted_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0017:c0000",
          "honor_watch_gs_pro.pdf:p0018:c0000",
          "honor_watch_gs_pro.pdf:p0018:c0001"
        ],
        "accepted_pages": [
          18,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 932
      },
      {
        "sample_id": "mmlb-0088-26320f1987",
        "selected_top3_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0023:c0001",
          "honor_watch_gs_pro.pdf:p0024:c0000",
          "honor_watch_gs_pro.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "honor_watch_gs_pro.pdf:p0023:c0001",
          "honor_watch_gs_pro.pdf:p0024:c0000",
          "honor_watch_gs_pro.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          22,
          24,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 948
      },
      {
        "sample_id": "mmlb-0089-76b7840e51",
        "selected_top3_chunk_ids": [
          "nova_y70.pdf:p0007:c0000",
          "nova_y70.pdf:p0008:c0000",
          "nova_y70.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "nova_y70.pdf:p0007:c0000",
          "nova_y70.pdf:p0008:c0000",
          "nova_y70.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 547
      },
      {
        "sample_id": "mmlb-0090-f06abeb030",
        "selected_top3_chunk_ids": [
          "nova_y70.pdf:p0029:c0000",
          "nova_y70.pdf:p0028:c0000",
          "nova_y70.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "nova_y70.pdf:p0029:c0000",
          "nova_y70.pdf:p0028:c0000",
          "nova_y70.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          26,
          29,
          30
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 795
      },
      {
        "sample_id": "mmlb-0092-2ab0ba8114",
        "selected_top3_chunk_ids": [
          "nova_y70.pdf:p0014:c0000",
          "nova_y70.pdf:p0003:c0000",
          "nova_y70.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "nova_y70.pdf:p0014:c0000",
          "nova_y70.pdf:p0003:c0000",
          "nova_y70.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          4,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 719
      },
      {
        "sample_id": "mmlb-0093-1ac1919306",
        "selected_top3_chunk_ids": [
          "nova_y70.pdf:p0010:c0001",
          "nova_y70.pdf:p0011:c0000",
          "nova_y70.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "nova_y70.pdf:p0010:c0001",
          "nova_y70.pdf:p0011:c0000",
          "nova_y70.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          11,
          12,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 952
      },
      {
        "sample_id": "mmlb-0094-7ff9edb06d",
        "selected_top3_chunk_ids": [
          "watch_d.pdf:p0014:c0000",
          "watch_d.pdf:p0013:c0000",
          "watch_d.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "watch_d.pdf:p0014:c0000",
          "watch_d.pdf:p0013:c0000",
          "watch_d.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 915
      },
      {
        "sample_id": "mmlb-0095-7c7f713408",
        "selected_top3_chunk_ids": [
          "watch_d.pdf:p0006:c0000",
          "watch_d.pdf:p0005:c0000",
          "watch_d.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "watch_d.pdf:p0006:c0000",
          "watch_d.pdf:p0005:c0000",
          "watch_d.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          6,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 682
      },
      {
        "sample_id": "mmlb-0096-a08ee21657",
        "selected_top3_chunk_ids": [
          "watch_d.pdf:p0001:c0000",
          "watch_d.pdf:p0008:c0000",
          "watch_d.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "watch_d.pdf:p0001:c0000",
          "watch_d.pdf:p0008:c0000",
          "watch_d.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          2,
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0097-3cdd05dc8d",
        "selected_top3_chunk_ids": [
          "watch_d.pdf:p0002:c0000",
          "watch_d.pdf:p0001:c0000",
          "watch_d.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "watch_d.pdf:p0002:c0000",
          "watch_d.pdf:p0001:c0000",
          "watch_d.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 623
      },
      {
        "sample_id": "mmlb-0099-c6fcf5fa4a",
        "selected_top3_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0024:c0000",
          "2024.ug.eprospectus.pdf:p0024:c0002",
          "2024.ug.eprospectus.pdf:p0025:c0001"
        ],
        "accepted_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0024:c0000",
          "2024.ug.eprospectus.pdf:p0024:c0002",
          "2024.ug.eprospectus.pdf:p0025:c0001"
        ],
        "accepted_pages": [
          25,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 802
      },
      {
        "sample_id": "mmlb-0100-54190b859a",
        "selected_top3_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0001:c0000",
          "2024.ug.eprospectus.pdf:p0002:c0000",
          "2024.ug.eprospectus.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0001:c0000",
          "2024.ug.eprospectus.pdf:p0002:c0000",
          "2024.ug.eprospectus.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0101-9a98999d6f",
        "selected_top3_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0002:c0000",
          "2024.ug.eprospectus.pdf:p0008:c0000",
          "2024.ug.eprospectus.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0002:c0000",
          "2024.ug.eprospectus.pdf:p0008:c0000",
          "2024.ug.eprospectus.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          3,
          9,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 864
      },
      {
        "sample_id": "mmlb-0103-d14209fde7",
        "selected_top3_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0005:c0000",
          "2024.ug.eprospectus.pdf:p0021:c0001",
          "2024.ug.eprospectus.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0005:c0000",
          "2024.ug.eprospectus.pdf:p0021:c0001",
          "2024.ug.eprospectus.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          6,
          10,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0104-fafe766c2f",
        "selected_top3_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0012:c0000",
          "2024.ug.eprospectus.pdf:p0011:c0001",
          "2024.ug.eprospectus.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "2024.ug.eprospectus.pdf:p0012:c0000",
          "2024.ug.eprospectus.pdf:p0011:c0001",
          "2024.ug.eprospectus.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 907
      },
      {
        "sample_id": "mmlb-0105-76a3b58443",
        "selected_top3_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0011:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0012:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0011:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          12,
          13
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0106-d233ba10db",
        "selected_top3_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0017:c0001",
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0005",
          "Bergen-Brochure-en-2022-23.pdf:p0043:c0003"
        ],
        "accepted_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0017:c0001",
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0005",
          "Bergen-Brochure-en-2022-23.pdf:p0043:c0003"
        ],
        "accepted_pages": [
          18,
          44,
          46
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0108-7b5ae357ec",
        "selected_top3_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0009:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0008:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0035:c0000"
        ],
        "accepted_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0009:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          9,
          10
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0109-48bf1497e9",
        "selected_top3_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0031:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0032:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0033:c0000"
        ],
        "accepted_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0031:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0032:c0000",
          "Bergen-Brochure-en-2022-23.pdf:p0033:c0000"
        ],
        "accepted_pages": [
          32,
          33,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 919
      },
      {
        "sample_id": "mmlb-0110-d620bd236d",
        "selected_top3_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0003",
          "Bergen-Brochure-en-2022-23.pdf:p0043:c0003",
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0002"
        ],
        "accepted_chunk_ids": [
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0003",
          "Bergen-Brochure-en-2022-23.pdf:p0043:c0003",
          "Bergen-Brochure-en-2022-23.pdf:p0045:c0002"
        ],
        "accepted_pages": [
          44,
          46
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0111-6ece5b543f",
        "selected_top3_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0026:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0004:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0026:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0004:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          5,
          9,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0113-bbeeb959ee",
        "selected_top3_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0039:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0033:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0039:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0033:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          14,
          34,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 692
      },
      {
        "sample_id": "mmlb-0114-341212326a",
        "selected_top3_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0033:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0038:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0039:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0033:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0038:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          34,
          39,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 787
      },
      {
        "sample_id": "mmlb-0115-ce03fa3181",
        "selected_top3_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0016:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0014:c0001",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0016:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0014:c0001",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 992
      },
      {
        "sample_id": "mmlb-0116-52d19bbec3",
        "selected_top3_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0021:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0016:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0021:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0016:c0000",
          "PG_2021.03.04_US-Views-on-China_FINAL.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          17,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0118-e1b8a58776",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0014:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0012:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0014:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0012:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          13,
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0119-caee88e5b7",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0015:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0010:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0015:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0010:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          11,
          16,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 962
      },
      {
        "sample_id": "mmlb-0120-1f9575b15d",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0004:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0004:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          4,
          5,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 951
      },
      {
        "sample_id": "mmlb-0121-9fd9661520",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0005:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0005:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          4,
          6,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0122-a5bcae8f9f",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0011:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0011:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          4,
          12,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0123-dde7ce7a98",
        "selected_top3_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0015:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0010:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0015:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0010:c0000",
          "PG_2020.03.09_US-Germany_FINAL.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          11,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0126-fccea1f2aa",
        "selected_top3_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0004:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0004:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 652
      },
      {
        "sample_id": "mmlb-0127-fabd100501",
        "selected_top3_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0004:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0004:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          3,
          5,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 333
      },
      {
        "sample_id": "mmlb-0129-462a0726c6",
        "selected_top3_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0001:c0001",
          "fd76bbefe469561966e5387aa709c482.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0002:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0001:c0001",
          "fd76bbefe469561966e5387aa709c482.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          3
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 865
      },
      {
        "sample_id": "mmlb-0130-b67f6c064f",
        "selected_top3_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0007:c0001",
          "fd76bbefe469561966e5387aa709c482.pdf:p0007:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "fd76bbefe469561966e5387aa709c482.pdf:p0007:c0001",
          "fd76bbefe469561966e5387aa709c482.pdf:p0007:c0000",
          "fd76bbefe469561966e5387aa709c482.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0132-ae3089c27f",
        "selected_top3_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0000:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0004:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0000:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0004:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          1,
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 811
      },
      {
        "sample_id": "mmlb-0134-4289700164",
        "selected_top3_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0002:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0011:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0002:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0011:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          3,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0135-b043be48be",
        "selected_top3_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0015:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0001:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0015:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0001:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          2,
          9,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0136-6108600c0d",
        "selected_top3_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0001:c0001",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0014:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0001:c0001",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0014:c0000",
          "379f44022bb27aa53efd5d322c7b57bf.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          2,
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 724
      },
      {
        "sample_id": "mmlb-0137-0612329677",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0015:c0002",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0014:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0015:c0002",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0014:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 988
      },
      {
        "sample_id": "mmlb-0139-20cdda8a8f",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          7,
          9,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0140-4def9ae87e",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0012:c0001"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          7,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0141-9b5b8aca10",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0016:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0016:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          14,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0142-d789f33979",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0017:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0011:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0017:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0011:c0001",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          12,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 950
      },
      {
        "sample_id": "mmlb-0143-2a5ce5960e",
        "selected_top3_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0012:c0001"
        ],
        "accepted_chunk_ids": [
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0010:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0006:c0000",
          "efd88e41c5f2606c57929cac6c1c0605.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          7,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0144-e50d5ca8ea",
        "selected_top3_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0019:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0019:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          19,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 27
      },
      {
        "sample_id": "mmlb-0146-be00009431",
        "selected_top3_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0004:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0004:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          5,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 29
      },
      {
        "sample_id": "mmlb-0147-4bb0ec5e83",
        "selected_top3_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0019:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0019:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          19,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 31
      },
      {
        "sample_id": "mmlb-0148-70e3ba6d3e",
        "selected_top3_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0004:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "edb88a99670417f64a6b719646aed326.pdf:p0018:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0004:c0000",
          "edb88a99670417f64a6b719646aed326.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          5,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 29
      },
      {
        "sample_id": "mmlb-0149-bed7dba260",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0151-4f0559745b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0152-a812221bb9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0153-decc42fdfd",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0155-6a1e0d253f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0157-737627b5d1",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0158-58e626b11d",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0159-521aad4a20",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0160-3fbf03494b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0161-51bb6c9364",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0163-c888086956",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0164-e9fc9e03f6",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0166-8050c9baa5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0167-9be0514fb6",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0169-f53b8a85cb",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0170-e9c2d48751",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0171-03b34dc822",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0173-9664695161",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0174-fec61153a3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0175-e2759bd0b9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0177-5dd5a4a8bd",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0178-30c72c6764",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0179-12442232b6",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0003:c0000",
          "2311.16502v3.pdf:p0002:c0001",
          "2311.16502v3.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0003:c0000",
          "2311.16502v3.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          4
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0180-631d7a9db7",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0016:c0000",
          "2311.16502v3.pdf:p0076:c0000",
          "2311.16502v3.pdf:p0077:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0016:c0000",
          "2311.16502v3.pdf:p0076:c0000"
        ],
        "accepted_pages": [
          17,
          77
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0181-747b1bd48b",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0019:c0002",
          "2311.16502v3.pdf:p0057:c0001",
          "2311.16502v3.pdf:p0099:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0019:c0002",
          "2311.16502v3.pdf:p0057:c0001",
          "2311.16502v3.pdf:p0099:c0001"
        ],
        "accepted_pages": [
          20,
          58,
          100
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 461
      },
      {
        "sample_id": "mmlb-0182-39c7ca7eb9",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0018:c0000",
          "2311.16502v3.pdf:p0102:c0000",
          "2311.16502v3.pdf:p0102:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0018:c0000",
          "2311.16502v3.pdf:p0102:c0000"
        ],
        "accepted_pages": [
          19,
          103
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0183-709b60a4af",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0006:c0002",
          "2311.16502v3.pdf:p0001:c0003",
          "2311.16502v3.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0006:c0002",
          "2311.16502v3.pdf:p0001:c0003",
          "2311.16502v3.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          2,
          7,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 939
      },
      {
        "sample_id": "mmlb-0186-fdb0b3f177",
        "selected_top3_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0002",
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0002",
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0188-b3b0ab0358",
        "selected_top3_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0017:c0000",
          "2303.08559v2.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          9,
          18
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0189-9251944170",
        "selected_top3_chunk_ids": [
          "2303.08559v2.pdf:p0014:c0000",
          "2303.08559v2.pdf:p0003:c0001",
          "2303.08559v2.pdf:p0013:c0002"
        ],
        "accepted_chunk_ids": [
          "2303.08559v2.pdf:p0014:c0000",
          "2303.08559v2.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          4,
          15
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0190-1992cb8ee8",
        "selected_top3_chunk_ids": [
          "2303.08559v2.pdf:p0005:c0000",
          "2303.08559v2.pdf:p0007:c0002",
          "2303.08559v2.pdf:p0000:c0001"
        ],
        "accepted_chunk_ids": [
          "2303.08559v2.pdf:p0005:c0000",
          "2303.08559v2.pdf:p0007:c0002",
          "2303.08559v2.pdf:p0000:c0001"
        ],
        "accepted_pages": [
          1,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0192-5a0d396454",
        "selected_top3_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0008:c0001",
          "2303.08559v2.pdf:p0008:c0002"
        ],
        "accepted_chunk_ids": [
          "2303.08559v2.pdf:p0008:c0000",
          "2303.08559v2.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0193-4166031b8e",
        "selected_top3_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0026:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0005:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0027:c0000"
        ],
        "accepted_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0026:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0005:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0027:c0000"
        ],
        "accepted_pages": [
          6,
          27,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0194-a55a037ad7",
        "selected_top3_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0033:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0020:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0033:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0020:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          21,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 741
      },
      {
        "sample_id": "mmlb-0196-3a6511b82e",
        "selected_top3_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0033:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0018:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0016:c0001"
        ],
        "accepted_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0033:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0018:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0016:c0001"
        ],
        "accepted_pages": [
          17,
          19,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 955
      },
      {
        "sample_id": "mmlb-0197-8a00f0c4c8",
        "selected_top3_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0036:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0011:c0002",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0022:c0000"
        ],
        "accepted_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0036:c0000",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0011:c0002",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0022:c0000"
        ],
        "accepted_pages": [
          12,
          23,
          37
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 904
      },
      {
        "sample_id": "mmlb-0198-1e0615a29e",
        "selected_top3_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0015:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0016:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0015:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0016:c0001",
          "guojixueshengshenghuozhinanyingwen9.1.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          16,
          17,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0199-0d04b9f4c0",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0005:c0000",
          "Macbook_air.pdf:p0070:c0000",
          "Macbook_air.pdf:p0044:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0005:c0000",
          "Macbook_air.pdf:p0070:c0000",
          "Macbook_air.pdf:p0044:c0000"
        ],
        "accepted_pages": [
          6,
          45,
          71
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 706
      },
      {
        "sample_id": "mmlb-0200-4cae2fe03f",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0032:c0000",
          "Macbook_air.pdf:p0033:c0000",
          "Macbook_air.pdf:p0031:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0032:c0000",
          "Macbook_air.pdf:p0033:c0000",
          "Macbook_air.pdf:p0031:c0000"
        ],
        "accepted_pages": [
          32,
          33,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 591
      },
      {
        "sample_id": "mmlb-0201-e79dc2c386",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0029:c0000",
          "Macbook_air.pdf:p0030:c0000",
          "Macbook_air.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0029:c0000",
          "Macbook_air.pdf:p0030:c0000",
          "Macbook_air.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          10,
          30,
          31
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 453
      },
      {
        "sample_id": "mmlb-0202-9fc3dad6e5",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0074:c0001",
          "Macbook_air.pdf:p0074:c0000",
          "Macbook_air.pdf:p0065:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0074:c0001",
          "Macbook_air.pdf:p0074:c0000",
          "Macbook_air.pdf:p0065:c0000"
        ],
        "accepted_pages": [
          66,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 898
      },
      {
        "sample_id": "mmlb-0203-2390941585",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0053:c0000",
          "Macbook_air.pdf:p0035:c0000",
          "Macbook_air.pdf:p0024:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0053:c0000",
          "Macbook_air.pdf:p0035:c0000",
          "Macbook_air.pdf:p0024:c0000"
        ],
        "accepted_pages": [
          25,
          36,
          54
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 590
      },
      {
        "sample_id": "mmlb-0204-3825891cf1",
        "selected_top3_chunk_ids": [
          "Macbook_air.pdf:p0033:c0000",
          "Macbook_air.pdf:p0001:c0000",
          "Macbook_air.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "Macbook_air.pdf:p0033:c0000",
          "Macbook_air.pdf:p0001:c0000",
          "Macbook_air.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          2,
          26,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 379
      },
      {
        "sample_id": "mmlb-0206-4116b174c7",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0003:c0000",
          "05-03-18-political-release.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0003:c0000",
          "05-03-18-political-release.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          4,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 859
      },
      {
        "sample_id": "mmlb-0208-f6b9ee210a",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0004:c0000",
          "05-03-18-political-release.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0004:c0000",
          "05-03-18-political-release.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0210-4d4960f6f6",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0012:c0000",
          "05-03-18-political-release.pdf:p0010:c0000",
          "05-03-18-political-release.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0012:c0000",
          "05-03-18-political-release.pdf:p0010:c0000",
          "05-03-18-political-release.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0212-bf82f356bb",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0010:c0000",
          "05-03-18-political-release.pdf:p0013:c0000",
          "05-03-18-political-release.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0010:c0000",
          "05-03-18-political-release.pdf:p0013:c0000",
          "05-03-18-political-release.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          11,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0214-3f79904a6e",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0009:c0000",
          "05-03-18-political-release.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0006:c0001",
          "05-03-18-political-release.pdf:p0009:c0000",
          "05-03-18-political-release.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0216-e26c03cf2d",
        "selected_top3_chunk_ids": [
          "05-03-18-political-release.pdf:p0003:c0000",
          "05-03-18-political-release.pdf:p0011:c0000",
          "05-03-18-political-release.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "05-03-18-political-release.pdf:p0003:c0000",
          "05-03-18-political-release.pdf:p0011:c0000",
          "05-03-18-political-release.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          4,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0218-32c43a21e2",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0012:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0013:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0012:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0013:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 735
      },
      {
        "sample_id": "mmlb-0219-014c3be6fb",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0005:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0021:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0005:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0021:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_pages": [
          2,
          6,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 931
      },
      {
        "sample_id": "mmlb-0221-efe551b780",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0016:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0016:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_pages": [
          2,
          4,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 565
      },
      {
        "sample_id": "mmlb-0223-61541211e0",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0019:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0019:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          2,
          4,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 562
      },
      {
        "sample_id": "mmlb-0225-dd85ce4834",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0015:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0015:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          4,
          16,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 830
      },
      {
        "sample_id": "mmlb-0227-5f12ca7869",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0018:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0018:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          2,
          4,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 563
      },
      {
        "sample_id": "mmlb-0229-4723532c6b",
        "selected_top3_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0016:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_chunk_ids": [
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0003:c0001",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0016:c0000",
          "PIP_Seniors-and-Tech-Use_040314.pdf:p0001:c0001"
        ],
        "accepted_pages": [
          2,
          4,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 565
      },
      {
        "sample_id": "mmlb-0230-73915334d6",
        "selected_top3_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0002",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0001:c0002"
        ],
        "accepted_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0002",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0001:c0002"
        ],
        "accepted_pages": [
          2,
          7,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 360
      },
      {
        "sample_id": "mmlb-0232-5a3f0be608",
        "selected_top3_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0000:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0003:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0000:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0003:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          1,
          4,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0234-dc8ce4a493",
        "selected_top3_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0002:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0002"
        ],
        "accepted_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0000",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0002:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0006:c0002"
        ],
        "accepted_pages": [
          3,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 881
      },
      {
        "sample_id": "mmlb-0235-d8d19e8973",
        "selected_top3_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0012:c0002",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0004:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0012:c0002",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0004:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          5,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 712
      },
      {
        "sample_id": "mmlb-0236-968aa6ea0b",
        "selected_top3_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0000:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0011:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0000:c0001",
          "0b85477387a9d0cc33fca0f4becaa0e5.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          1,
          12,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 854
      },
      {
        "sample_id": "mmlb-0237-02bd54b56d",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0000:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0001"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0000:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0001"
        ],
        "accepted_pages": [
          1,
          7,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 607
      },
      {
        "sample_id": "mmlb-0238-8b0656bd25",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          3,
          6,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 335
      },
      {
        "sample_id": "mmlb-0239-c94f3e3347",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0011:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0011:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          9,
          10,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0240-9da68e2817",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0011:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0001"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0011:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0001"
        ],
        "accepted_pages": [
          12,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0241-1b2f081b45",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0009:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0009:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          7,
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0242-99685eafdd",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0013:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0013:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          8,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0243-50e0895eaf",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0013:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0013:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          8,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0244-9608a533e3",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0014:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0004:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0000:c0001"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0014:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0004:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0000:c0001"
        ],
        "accepted_pages": [
          1,
          5,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 937
      },
      {
        "sample_id": "mmlb-0248-a4551fa648",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0003:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0005:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0003:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0005:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          4,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 545
      },
      {
        "sample_id": "mmlb-0249-3ba7ad5ef9",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0005:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0002:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0005:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          3,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 744
      },
      {
        "sample_id": "mmlb-0250-016ef56118",
        "selected_top3_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0000:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0015:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0015:c0001"
        ],
        "accepted_chunk_ids": [
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0000:c0001",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0015:c0000",
          "8e7c4cb542ad160f80fb3d795ada35d8.pdf:p0015:c0001"
        ],
        "accepted_pages": [
          1,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 937
      },
      {
        "sample_id": "mmlb-0251-ca8caaf6d3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0253-6e7dccc1a5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0255-c15e0a8759",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0257-1f0c901d79",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0258-d687253f6a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0259-7fa779f14f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0260-9683a4bf57",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0262-9d853afe1c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0264-5dc6e76ba2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0265-65352687b3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0267-68dc1d4ca3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0269-b59218e9b1",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0270-9b6f34b804",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0272-00690f8405",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0274-fc3e1a8c1f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0275-da31714393",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0277-71e7cc6245",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0278-378d40f0af",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0280-2f712f1f7f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0281-da46d5a916",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0000:c0001",
          "2310.07609v1.pdf:p0000:c0000",
          "2310.07609v1.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0000:c0001",
          "2310.07609v1.pdf:p0000:c0000",
          "2310.07609v1.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          1,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0283-72f7d02bbe",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0006:c0000",
          "2310.07609v1.pdf:p0008:c0001",
          "2310.07609v1.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0006:c0000",
          "2310.07609v1.pdf:p0008:c0001",
          "2310.07609v1.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0285-3ceaa7fe73",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0005:c0002",
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0001:c0002"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0005:c0002",
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0001:c0002"
        ],
        "accepted_pages": [
          2,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 551
      },
      {
        "sample_id": "mmlb-0286-2bb64efd36",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0005:c0001",
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0001:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0005:c0001",
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0001:c0001"
        ],
        "accepted_pages": [
          2,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0287-cdb34901a2",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0002:c0002",
          "2310.07609v1.pdf:p0006:c0001",
          "2310.07609v1.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0002:c0002",
          "2310.07609v1.pdf:p0006:c0001",
          "2310.07609v1.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          3,
          4,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0288-5943c00392",
        "selected_top3_chunk_ids": [
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0005:c0000",
          "2310.07609v1.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.07609v1.pdf:p0004:c0001",
          "2310.07609v1.pdf:p0005:c0000",
          "2310.07609v1.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0289-0978ddef79",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0003:c0001",
          "2303.05039v2.pdf:p0002:c0003",
          "2303.05039v2.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0003:c0001",
          "2303.05039v2.pdf:p0002:c0003",
          "2303.05039v2.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0291-9415eabd84",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0003:c0001",
          "2303.05039v2.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0003:c0001",
          "2303.05039v2.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0293-d141f58e72",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0003:c0002",
          "2303.05039v2.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0003:c0002",
          "2303.05039v2.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0294-a4a94a2b7a",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0005:c0001",
          "2303.05039v2.pdf:p0001:c0002"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0004:c0002",
          "2303.05039v2.pdf:p0005:c0001",
          "2303.05039v2.pdf:p0001:c0002"
        ],
        "accepted_pages": [
          2,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0295-b9702bb987",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0006:c0002",
          "2303.05039v2.pdf:p0001:c0002",
          "2303.05039v2.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0006:c0002",
          "2303.05039v2.pdf:p0001:c0002",
          "2303.05039v2.pdf:p0004:c0002"
        ],
        "accepted_pages": [
          2,
          5,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0296-e446af27e0",
        "selected_top3_chunk_ids": [
          "2303.05039v2.pdf:p0006:c0002",
          "2303.05039v2.pdf:p0004:c0001",
          "2303.05039v2.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "2303.05039v2.pdf:p0006:c0002",
          "2303.05039v2.pdf:p0004:c0001",
          "2303.05039v2.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0297-2970139c6e",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0013:c0002",
          "2305.13186v3.pdf:p0015:c0000",
          "2305.13186v3.pdf:p0025:c0001"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0013:c0002",
          "2305.13186v3.pdf:p0015:c0000",
          "2305.13186v3.pdf:p0025:c0001"
        ],
        "accepted_pages": [
          14,
          16,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 871
      },
      {
        "sample_id": "mmlb-0299-f0532c061d",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0003:c0002",
          "2305.13186v3.pdf:p0003:c0001",
          "2305.13186v3.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0003:c0002",
          "2305.13186v3.pdf:p0003:c0001",
          "2305.13186v3.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0300-ee5f8354d8",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0000:c0002",
          "2305.13186v3.pdf:p0008:c0000",
          "2305.13186v3.pdf:p0001:c0002"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0000:c0002",
          "2305.13186v3.pdf:p0008:c0000",
          "2305.13186v3.pdf:p0001:c0002"
        ],
        "accepted_pages": [
          1,
          2,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 905
      },
      {
        "sample_id": "mmlb-0302-df5042ebe3",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0012:c0001",
          "2305.13186v3.pdf:p0003:c0000",
          "2305.13186v3.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0012:c0001",
          "2305.13186v3.pdf:p0003:c0000",
          "2305.13186v3.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          4,
          10,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0303-3317e37731",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0008:c0000",
          "2305.13186v3.pdf:p0000:c0001",
          "2305.13186v3.pdf:p0012:c0001"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0008:c0000",
          "2305.13186v3.pdf:p0000:c0001",
          "2305.13186v3.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          1,
          9,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0304-a26fb710ed",
        "selected_top3_chunk_ids": [
          "2305.13186v3.pdf:p0015:c0000",
          "2305.13186v3.pdf:p0012:c0001",
          "2305.13186v3.pdf:p0001:c0002"
        ],
        "accepted_chunk_ids": [
          "2305.13186v3.pdf:p0015:c0000",
          "2305.13186v3.pdf:p0012:c0001",
          "2305.13186v3.pdf:p0001:c0002"
        ],
        "accepted_pages": [
          2,
          13,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 822
      },
      {
        "sample_id": "mmlb-0305-f1576c2ab5",
        "selected_top3_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0022:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0021:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0021:c0001"
        ],
        "accepted_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0022:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0021:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0021:c0001"
        ],
        "accepted_pages": [
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0307-c6007d9e43",
        "selected_top3_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0024:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0002:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0024:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0002:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          3,
          19,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0309-74145208dc",
        "selected_top3_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0026:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0002:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0026:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0002:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          3,
          24,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0311-06c1016260",
        "selected_top3_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0028:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0022:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0035:c0000"
        ],
        "accepted_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0028:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0022:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0035:c0000"
        ],
        "accepted_pages": [
          23,
          29,
          36
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0312-cc2fd0a2d3",
        "selected_top3_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0036:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0015:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0033:c0000"
        ],
        "accepted_chunk_ids": [
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0036:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0015:c0000",
          "91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf:p0033:c0000"
        ],
        "accepted_pages": [
          16,
          34,
          37
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 538
      },
      {
        "sample_id": "mmlb-0313-60413fcc1f",
        "selected_top3_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          54
        ],
        "accepted_chunks": 1,
        "retained_qwen_content_tokens": 54
      },
      {
        "sample_id": "mmlb-0315-7582dc05fc",
        "selected_top3_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          54
        ],
        "accepted_chunks": 1,
        "retained_qwen_content_tokens": 54
      },
      {
        "sample_id": "mmlb-0317-715e0ef0e4",
        "selected_top3_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          54
        ],
        "accepted_chunks": 1,
        "retained_qwen_content_tokens": 54
      },
      {
        "sample_id": "mmlb-0318-756ed3f2c3",
        "selected_top3_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          54
        ],
        "accepted_chunks": 1,
        "retained_qwen_content_tokens": 54
      },
      {
        "sample_id": "mmlb-0319-c4bde2b79d",
        "selected_top3_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "bdf54dxa.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          54
        ],
        "accepted_chunks": 1,
        "retained_qwen_content_tokens": 54
      },
      {
        "sample_id": "mmlb-0320-6bbd6e022d",
        "selected_top3_chunk_ids": [
          "obs-productdesc-en.pdf:p0050:c0001",
          "obs-productdesc-en.pdf:p0025:c0000",
          "obs-productdesc-en.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "obs-productdesc-en.pdf:p0050:c0001",
          "obs-productdesc-en.pdf:p0025:c0000",
          "obs-productdesc-en.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          24,
          26,
          51
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 690
      },
      {
        "sample_id": "mmlb-0322-86b02cd01a",
        "selected_top3_chunk_ids": [
          "obs-productdesc-en.pdf:p0040:c0000",
          "obs-productdesc-en.pdf:p0009:c0000",
          "obs-productdesc-en.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "obs-productdesc-en.pdf:p0040:c0000",
          "obs-productdesc-en.pdf:p0009:c0000",
          "obs-productdesc-en.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          10,
          41
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 830
      },
      {
        "sample_id": "mmlb-0324-4d55c033c7",
        "selected_top3_chunk_ids": [
          "obs-productdesc-en.pdf:p0011:c0000",
          "obs-productdesc-en.pdf:p0035:c0000",
          "obs-productdesc-en.pdf:p0034:c0000"
        ],
        "accepted_chunk_ids": [
          "obs-productdesc-en.pdf:p0011:c0000",
          "obs-productdesc-en.pdf:p0035:c0000",
          "obs-productdesc-en.pdf:p0034:c0000"
        ],
        "accepted_pages": [
          12,
          35,
          36
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 572
      },
      {
        "sample_id": "mmlb-0326-6fd4656cb8",
        "selected_top3_chunk_ids": [
          "obs-productdesc-en.pdf:p0020:c0000",
          "obs-productdesc-en.pdf:p0021:c0000",
          "obs-productdesc-en.pdf:p0046:c0000"
        ],
        "accepted_chunk_ids": [
          "obs-productdesc-en.pdf:p0020:c0000",
          "obs-productdesc-en.pdf:p0021:c0000",
          "obs-productdesc-en.pdf:p0046:c0000"
        ],
        "accepted_pages": [
          21,
          22,
          47
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 575
      },
      {
        "sample_id": "mmlb-0327-4201c6d38d",
        "selected_top3_chunk_ids": [
          "obs-productdesc-en.pdf:p0039:c0000",
          "obs-productdesc-en.pdf:p0040:c0000",
          "obs-productdesc-en.pdf:p0028:c0000"
        ],
        "accepted_chunk_ids": [
          "obs-productdesc-en.pdf:p0039:c0000",
          "obs-productdesc-en.pdf:p0040:c0000",
          "obs-productdesc-en.pdf:p0028:c0000"
        ],
        "accepted_pages": [
          29,
          40,
          41
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 923
      },
      {
        "sample_id": "mmlb-0328-414769fe9a",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          6,
          9,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 793
      },
      {
        "sample_id": "mmlb-0330-00a6256fc7",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          5,
          6,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0331-c09ac4b4cb",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0007:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0014:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0007:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0014:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          8,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0332-60087897fb",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0010:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0011:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0010:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0011:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 946
      },
      {
        "sample_id": "mmlb-0333-939c5d6703",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0002:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0008:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0002:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          3,
          5,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 757
      },
      {
        "sample_id": "mmlb-0334-248a74d949",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0010:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0011:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0010:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0011:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          11,
          12,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 764
      },
      {
        "sample_id": "mmlb-0335-7b18b86d53",
        "selected_top3_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0000",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0004:c0001",
          "GPL-Graduate-Studies-Professional-Learning-Brochure-Jul-2021.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          5,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0336-896138e1af",
        "selected_top3_chunk_ids": [
          "welcome-to-nus.pdf:p0001:c0000",
          "welcome-to-nus.pdf:p0015:c0000",
          "welcome-to-nus.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "welcome-to-nus.pdf:p0001:c0000",
          "welcome-to-nus.pdf:p0015:c0000",
          "welcome-to-nus.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          2,
          16,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 254
      },
      {
        "sample_id": "mmlb-0338-fe02374923",
        "selected_top3_chunk_ids": [
          "welcome-to-nus.pdf:p0009:c0000",
          "welcome-to-nus.pdf:p0011:c0001",
          "welcome-to-nus.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "welcome-to-nus.pdf:p0009:c0000",
          "welcome-to-nus.pdf:p0011:c0001",
          "welcome-to-nus.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 923
      },
      {
        "sample_id": "mmlb-0340-85adde78e9",
        "selected_top3_chunk_ids": [
          "welcome-to-nus.pdf:p0007:c0000",
          "welcome-to-nus.pdf:p0010:c0000",
          "welcome-to-nus.pdf:p0010:c0001"
        ],
        "accepted_chunk_ids": [
          "welcome-to-nus.pdf:p0007:c0000",
          "welcome-to-nus.pdf:p0010:c0000",
          "welcome-to-nus.pdf:p0010:c0001"
        ],
        "accepted_pages": [
          8,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 707
      },
      {
        "sample_id": "mmlb-0341-fa191b19d3",
        "selected_top3_chunk_ids": [
          "welcome-to-nus.pdf:p0001:c0000",
          "welcome-to-nus.pdf:p0015:c0000",
          "welcome-to-nus.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "welcome-to-nus.pdf:p0001:c0000",
          "welcome-to-nus.pdf:p0015:c0000",
          "welcome-to-nus.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          2,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 442
      },
      {
        "sample_id": "mmlb-0342-7736e222d4",
        "selected_top3_chunk_ids": [
          "welcome-to-nus.pdf:p0003:c0000",
          "welcome-to-nus.pdf:p0011:c0000",
          "welcome-to-nus.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "welcome-to-nus.pdf:p0003:c0000",
          "welcome-to-nus.pdf:p0011:c0000",
          "welcome-to-nus.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          4,
          6,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 988
      },
      {
        "sample_id": "mmlb-0343-c994f912ee",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0006:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0006:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0345-f2db741463",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0006:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0006:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0347-6d4fcfa5b6",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0008:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0008:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0007:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0348-b229a35472",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0012:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0003:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0012:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          4,
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0350-2b6dff002b",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0014:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0013:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0014:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0013:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0351-3af9f6dc14",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0016:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0015:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0016:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0015:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0352-54268878e8",
        "selected_top3_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0020:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0021:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0020:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0021:c0000",
          "PP_2019.01.17_Trump-economy_FINAL2.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          20,
          21,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0353-5ee1bc77db",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0020:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0018:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0020:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0018:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          19,
          20,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0355-51448df754",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0018:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0020:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0018:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0020:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          7,
          19,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 858
      },
      {
        "sample_id": "mmlb-0357-af12499eaa",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0008:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0007:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0008:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0007:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1008
      },
      {
        "sample_id": "mmlb-0359-e8dc9e1ce6",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          7,
          12,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0360-5fd6dd4b93",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0013:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0013:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          12,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 698
      },
      {
        "sample_id": "mmlb-0362-2a654379b8",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0015:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0015:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0014:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          7,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 814
      },
      {
        "sample_id": "mmlb-0363-3d4c0331f1",
        "selected_top3_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0017:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0016:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0017:c0000",
          "PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          17,
          18
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0364-618dad6e71",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0366-9354637ad9",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0018:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          13,
          19
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0368-cf57a17280",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0014:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0014:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          15
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0370-f85b67ca30",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0011:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0010:c0001"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          9,
          12
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0371-7ca1088202",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          9,
          10,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0372-af4646bde9",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0014:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0014:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          15,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0373-f607af1fe1",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9,
          20
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0375-91ee5a330f",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          13,
          20
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0377-1c21fd497f",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0002"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0015:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0002"
        ],
        "accepted_pages": [
          10,
          16,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 747
      },
      {
        "sample_id": "mmlb-0378-593e38ba91",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0002",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0001"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0002",
          "afe620b9beac86c1027b96d31d396407.pdf:p0016:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0001"
        ],
        "accepted_pages": [
          9,
          17,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0379-09afc34221",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0001",
          "afe620b9beac86c1027b96d31d396407.pdf:p0009:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0380-cb75d613f4",
        "selected_top3_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0017:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "afe620b9beac86c1027b96d31d396407.pdf:p0017:c0000",
          "afe620b9beac86c1027b96d31d396407.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          18,
          20
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0381-0889faf865",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0382-55d883d6a5",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0003:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0003:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          4,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0383-848ceff0b0",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0001:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0001",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0001:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0001",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          2,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 324
      },
      {
        "sample_id": "mmlb-0385-f12df6fe26",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0386-5af4bc90fc",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          6
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0387-7154dde6d0",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0000:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0000:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 675
      },
      {
        "sample_id": "mmlb-0389-1d895469ee",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0009:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0009:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 702
      },
      {
        "sample_id": "mmlb-0390-462168a678",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0004:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 875
      },
      {
        "sample_id": "mmlb-0391-1bddf2ff88",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0001",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0001",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          3,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 567
      },
      {
        "sample_id": "mmlb-0393-936e774ee4",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0005:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          3,
          6,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 903
      },
      {
        "sample_id": "mmlb-0396-6b23c66824",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 752
      },
      {
        "sample_id": "mmlb-0398-c3013cd546",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0016:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0002:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0016:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          3,
          13,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 833
      },
      {
        "sample_id": "mmlb-0399-419f43c8da",
        "selected_top3_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0006:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0006:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0010:c0000",
          "e79deb02a0c0e87511080836c5d4347b.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          7,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0401-b43d100ecd",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0402-4abd6ac9d8",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0403-91c72853a7",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0404-a8aaeea177",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0407-2203a3e529",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0409-a135230315",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0410-e84041320a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0412-f6e9e2d7ec",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0413-f2ae94ddad",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0414-94c716d5dd",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0416-0f0ee30fd9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0418-b44bdb29cc",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0420-25784f618e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0422-571ec5dc38",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0423-450cb64a89",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0425-e1ed10d332",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0426-4ed11d75ac",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0428-d4cb4b0db9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0429-a35241eab7",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0431-e35273bf53",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0433-d00b041ca1",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0434-1cf77f7da5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0435-2c27993c7b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0436-b62b21caa5",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0004:c0000",
          "SnapNTell.pdf:p0000:c0001",
          "SnapNTell.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0004:c0000",
          "SnapNTell.pdf:p0000:c0001",
          "SnapNTell.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          1,
          5,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0438-d449e9335a",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0014:c0000",
          "SnapNTell.pdf:p0016:c0000",
          "SnapNTell.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0014:c0000",
          "SnapNTell.pdf:p0016:c0000",
          "SnapNTell.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 988
      },
      {
        "sample_id": "mmlb-0439-eab37e8725",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0012:c0000",
          "SnapNTell.pdf:p0002:c0000",
          "SnapNTell.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0012:c0000",
          "SnapNTell.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          13
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0441-c124fac59b",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0019:c0000",
          "SnapNTell.pdf:p0012:c0000",
          "SnapNTell.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0019:c0000",
          "SnapNTell.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          20
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0442-11ae49cc06",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0018:c0000",
          "SnapNTell.pdf:p0012:c0000",
          "SnapNTell.pdf:p0003:c0002"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0018:c0000",
          "SnapNTell.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          19
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0443-adad5a7088",
        "selected_top3_chunk_ids": [
          "SnapNTell.pdf:p0019:c0000",
          "SnapNTell.pdf:p0018:c0000",
          "SnapNTell.pdf:p0003:c0002"
        ],
        "accepted_chunk_ids": [
          "SnapNTell.pdf:p0019:c0000",
          "SnapNTell.pdf:p0018:c0000",
          "SnapNTell.pdf:p0003:c0002"
        ],
        "accepted_pages": [
          4,
          19,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0444-76ce8cc52c",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0021:c0001",
          "RAR.pdf:p0022:c0000",
          "RAR.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0021:c0001",
          "RAR.pdf:p0022:c0000",
          "RAR.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          19,
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0446-5893b2d916",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0007:c0000",
          "RAR.pdf:p0020:c0001",
          "RAR.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0007:c0000",
          "RAR.pdf:p0020:c0001",
          "RAR.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          8,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0448-c4efe88841",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0006:c0000",
          "RAR.pdf:p0010:c0001",
          "RAR.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0006:c0000",
          "RAR.pdf:p0010:c0001",
          "RAR.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          7,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0449-f1414ac761",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0024:c0000",
          "RAR.pdf:p0024:c0001",
          "RAR.pdf:p0023:c0002"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0024:c0000",
          "RAR.pdf:p0024:c0001"
        ],
        "accepted_pages": [
          25
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0451-291d1c9284",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0010:c0000",
          "RAR.pdf:p0010:c0001",
          "RAR.pdf:p0024:c0000"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0010:c0000",
          "RAR.pdf:p0010:c0001"
        ],
        "accepted_pages": [
          11
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0452-b69eda5ba2",
        "selected_top3_chunk_ids": [
          "RAR.pdf:p0008:c0000",
          "RAR.pdf:p0006:c0001",
          "RAR.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "RAR.pdf:p0008:c0000",
          "RAR.pdf:p0006:c0001",
          "RAR.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          7,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0453-1a3d3d60b7",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0000:c0001",
          "STEPBACK.pdf:p0020:c0000",
          "STEPBACK.pdf:p0019:c0001"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0000:c0001",
          "STEPBACK.pdf:p0020:c0000",
          "STEPBACK.pdf:p0019:c0001"
        ],
        "accepted_pages": [
          1,
          20,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 922
      },
      {
        "sample_id": "mmlb-0454-e6cbde1e16",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0003:c0001",
          "STEPBACK.pdf:p0003:c0000",
          "STEPBACK.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0003:c0001",
          "STEPBACK.pdf:p0003:c0000",
          "STEPBACK.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0456-a01ccef7c4",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0007:c0000",
          "STEPBACK.pdf:p0011:c0000",
          "STEPBACK.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0007:c0000",
          "STEPBACK.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          8,
          12
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0457-46283460fe",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0006:c0001",
          "STEPBACK.pdf:p0007:c0001",
          "STEPBACK.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0006:c0001",
          "STEPBACK.pdf:p0007:c0001",
          "STEPBACK.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0459-4fa56cdb7c",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0019:c0001",
          "STEPBACK.pdf:p0013:c0001",
          "STEPBACK.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0019:c0001",
          "STEPBACK.pdf:p0013:c0001",
          "STEPBACK.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          14,
          19,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 879
      },
      {
        "sample_id": "mmlb-0460-772ffadb31",
        "selected_top3_chunk_ids": [
          "STEPBACK.pdf:p0005:c0001",
          "STEPBACK.pdf:p0002:c0000",
          "STEPBACK.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "STEPBACK.pdf:p0005:c0001",
          "STEPBACK.pdf:p0002:c0000",
          "STEPBACK.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          3,
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0461-6adb660cfe",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0058:c0000",
          "t480_ug_en.pdf:p0021:c0000",
          "t480_ug_en.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0058:c0000",
          "t480_ug_en.pdf:p0021:c0000",
          "t480_ug_en.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          21,
          22,
          59
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0462-7b9c4149d9",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0042:c0000",
          "t480_ug_en.pdf:p0039:c0000",
          "t480_ug_en.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0042:c0000",
          "t480_ug_en.pdf:p0039:c0000",
          "t480_ug_en.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          40,
          42,
          43
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0463-6332a38636",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0051:c0000",
          "t480_ug_en.pdf:p0019:c0000",
          "t480_ug_en.pdf:p0050:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0051:c0000",
          "t480_ug_en.pdf:p0019:c0000",
          "t480_ug_en.pdf:p0050:c0000"
        ],
        "accepted_pages": [
          20,
          51,
          52
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0464-ff4b612759",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0138:c0000",
          "t480_ug_en.pdf:p0140:c0000",
          "t480_ug_en.pdf:p0118:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0138:c0000",
          "t480_ug_en.pdf:p0140:c0000",
          "t480_ug_en.pdf:p0118:c0000"
        ],
        "accepted_pages": [
          119,
          139,
          141
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 572
      },
      {
        "sample_id": "mmlb-0465-c5b72d93ec",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0079:c0000",
          "t480_ug_en.pdf:p0028:c0000",
          "t480_ug_en.pdf:p0078:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0079:c0000",
          "t480_ug_en.pdf:p0028:c0000",
          "t480_ug_en.pdf:p0078:c0000"
        ],
        "accepted_pages": [
          29,
          79,
          80
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0467-0f5f90674b",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0072:c0001",
          "t480_ug_en.pdf:p0158:c0000",
          "t480_ug_en.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0072:c0001",
          "t480_ug_en.pdf:p0158:c0000",
          "t480_ug_en.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          17,
          73,
          159
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 877
      },
      {
        "sample_id": "mmlb-0469-16bd1d4af4",
        "selected_top3_chunk_ids": [
          "t480_ug_en.pdf:p0149:c0000",
          "t480_ug_en.pdf:p0003:c0003",
          "t480_ug_en.pdf:p0134:c0000"
        ],
        "accepted_chunk_ids": [
          "t480_ug_en.pdf:p0149:c0000",
          "t480_ug_en.pdf:p0003:c0003",
          "t480_ug_en.pdf:p0134:c0000"
        ],
        "accepted_pages": [
          4,
          135,
          150
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 710
      },
      {
        "sample_id": "mmlb-0470-6f932773e0",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0018:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0054:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0090:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0018:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0054:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0090:c0000"
        ],
        "accepted_pages": [
          19,
          55,
          91
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 835
      },
      {
        "sample_id": "mmlb-0472-d2aa929946",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0014:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0013:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0037:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0014:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0013:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0037:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 470
      },
      {
        "sample_id": "mmlb-0473-25dab34ab9",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0028:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0002:c0002",
          "User_Manual_1500S_Classic_EN.pdf:p0044:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0028:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0002:c0002",
          "User_Manual_1500S_Classic_EN.pdf:p0044:c0000"
        ],
        "accepted_pages": [
          3,
          29,
          45
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 343
      },
      {
        "sample_id": "mmlb-0474-8845975685",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0003:c0008",
          "User_Manual_1500S_Classic_EN.pdf:p0028:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0049:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0003:c0008",
          "User_Manual_1500S_Classic_EN.pdf:p0028:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0049:c0000"
        ],
        "accepted_pages": [
          4,
          29,
          50
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 606
      },
      {
        "sample_id": "mmlb-0476-1a9ed16c58",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0055:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0056:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0003:c0011"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0055:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0056:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0003:c0011"
        ],
        "accepted_pages": [
          4,
          56,
          57
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 313
      },
      {
        "sample_id": "mmlb-0477-4f6a5eaaa7",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0038:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0057:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0093:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0038:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0057:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0093:c0000"
        ],
        "accepted_pages": [
          39,
          58,
          94
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 792
      },
      {
        "sample_id": "mmlb-0478-d5e700b8c2",
        "selected_top3_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0088:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0087:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0090:c0000"
        ],
        "accepted_chunk_ids": [
          "User_Manual_1500S_Classic_EN.pdf:p0088:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0087:c0000",
          "User_Manual_1500S_Classic_EN.pdf:p0090:c0000"
        ],
        "accepted_pages": [
          88,
          89,
          91
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0480-a6998c8be5",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0020:c0001",
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0020:c0001",
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          12,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 286
      },
      {
        "sample_id": "mmlb-0482-dc5525a498",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0020:c0001",
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0016:c0002"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0020:c0001",
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0016:c0002"
        ],
        "accepted_pages": [
          12,
          17,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 300
      },
      {
        "sample_id": "mmlb-0483-6e18a132a2",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0005:c0000",
          "camry_ebrochure.pdf:p0008:c0002",
          "camry_ebrochure.pdf:p0018:c0002"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0005:c0000",
          "camry_ebrochure.pdf:p0008:c0002",
          "camry_ebrochure.pdf:p0018:c0002"
        ],
        "accepted_pages": [
          6,
          9,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 940
      },
      {
        "sample_id": "mmlb-0484-8d1c70c230",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0013:c0000",
          "camry_ebrochure.pdf:p0022:c0001"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0011:c0003",
          "camry_ebrochure.pdf:p0013:c0000",
          "camry_ebrochure.pdf:p0022:c0001"
        ],
        "accepted_pages": [
          12,
          14,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 516
      },
      {
        "sample_id": "mmlb-0485-96f473a5c4",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0017:c0001",
          "camry_ebrochure.pdf:p0010:c0000",
          "camry_ebrochure.pdf:p0008:c0002"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0017:c0001",
          "camry_ebrochure.pdf:p0010:c0000",
          "camry_ebrochure.pdf:p0008:c0002"
        ],
        "accepted_pages": [
          9,
          11,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0487-315e753786",
        "selected_top3_chunk_ids": [
          "camry_ebrochure.pdf:p0019:c0000",
          "camry_ebrochure.pdf:p0009:c0002",
          "camry_ebrochure.pdf:p0022:c0001"
        ],
        "accepted_chunk_ids": [
          "camry_ebrochure.pdf:p0019:c0000",
          "camry_ebrochure.pdf:p0009:c0002",
          "camry_ebrochure.pdf:p0022:c0001"
        ],
        "accepted_pages": [
          10,
          20,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0488-fccd008982",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0000:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0004:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0000:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0004:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          1,
          5,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 632
      },
      {
        "sample_id": "mmlb-0490-e792c37c66",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0006:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0002:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0006:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0002:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 403
      },
      {
        "sample_id": "mmlb-0492-4bac6a5ab7",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0007:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0017:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0007:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0017:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          8,
          14,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 337
      },
      {
        "sample_id": "mmlb-0493-4b12946170",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0008:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0013:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0008:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0013:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 340
      },
      {
        "sample_id": "mmlb-0494-a59c607717",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0010:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0012:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0010:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0012:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 380
      },
      {
        "sample_id": "mmlb-0495-04509c6854",
        "selected_top3_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0022:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0025:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0022:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0025:c0000",
          "q1-2023-bilibili-inc-investor-presentation.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          21,
          23,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 834
      },
      {
        "sample_id": "mmlb-0496-3b92805b4c",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0005:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0005:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          6,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0497-bc859cca89",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0005:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0005:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          6,
          12,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0498-a2ea17c5e4",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0006:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0016:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0024:c0000"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0006:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0016:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0024:c0000"
        ],
        "accepted_pages": [
          7,
          17,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 840
      },
      {
        "sample_id": "mmlb-0499-3b9fd85c18",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0009:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0008:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0009:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0008:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0500-81601fc54c",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0012:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0016:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0012:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0016:c0001",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          13,
          17,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 785
      },
      {
        "sample_id": "mmlb-0501-2cfbc0483d",
        "selected_top3_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0020:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0021:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0010:c0001"
        ],
        "accepted_chunk_ids": [
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0020:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0021:c0000",
          "Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf:p0010:c0001"
        ],
        "accepted_pages": [
          11,
          21,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 974
      },
      {
        "sample_id": "mmlb-0502-977cd337d7",
        "selected_top3_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0094:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0091:c0001",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0092:c0000"
        ],
        "accepted_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0094:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0091:c0001",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0092:c0000"
        ],
        "accepted_pages": [
          92,
          93,
          95
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 923
      },
      {
        "sample_id": "mmlb-0503-a8752f3948",
        "selected_top3_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0016:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0063:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0063:c0001"
        ],
        "accepted_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0016:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0063:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0063:c0001"
        ],
        "accepted_pages": [
          17,
          64
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 923
      },
      {
        "sample_id": "mmlb-0504-7d2945ab62",
        "selected_top3_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0097:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0095:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0097:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0095:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          22,
          96,
          98
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0506-f703f7216d",
        "selected_top3_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0085:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0017:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0084:c0000"
        ],
        "accepted_chunk_ids": [
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0085:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0017:c0000",
          "PRE_2022.09.29_NSL-politics_REPORT.pdf:p0084:c0000"
        ],
        "accepted_pages": [
          18,
          85,
          86
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0507-e981695bd5",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0002:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          7
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0509-8ad6d7d4ce",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0007:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0007:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0511-56861e4a71",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0010:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0010:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          11,
          13,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0513-1f88efea65",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0009:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0009:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0514-2825d5f656",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0007:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0007:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0515-71bb11e295",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0001:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0001"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0001:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          1,
          2,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 955
      },
      {
        "sample_id": "mmlb-0516-5d6b552eaa",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0009:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0009:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0517-cbfed8c897",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          1,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0518-3823921453",
        "selected_top3_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0014:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0002"
        ],
        "accepted_chunk_ids": [
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0014:c0001",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0000:c0000",
          "8dfc21ec151fb9d3578fc32d5c4e5df9.pdf:p0012:c0002"
        ],
        "accepted_pages": [
          1,
          13,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 930
      },
      {
        "sample_id": "mmlb-0519-3a7f27e391",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0522-d865bc0997",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0524-b27d0d6703",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0525-5720c0d1e4",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0526-3ebea1b108",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0527-42aa8b3b3d",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0529-e94ea9b06e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0530-144ac4220b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0531-c3493daee1",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0533-a4a1aef7fa",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0534-ff40581c57",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0535-bd5c596964",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0536-fec8adb31a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0537-09488961e4",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0538-abbb65835c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0539-c005840f0a",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0109:c0000",
          "2309.17421v2.pdf:p0034:c0001",
          "2309.17421v2.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0109:c0000",
          "2309.17421v2.pdf:p0034:c0001",
          "2309.17421v2.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          17,
          35,
          110
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0540-2c0247fc2f",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0006:c0000",
          "2309.17421v2.pdf:p0027:c0000",
          "2309.17421v2.pdf:p0148:c0000"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0006:c0000",
          "2309.17421v2.pdf:p0027:c0000",
          "2309.17421v2.pdf:p0148:c0000"
        ],
        "accepted_pages": [
          7,
          28,
          149
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 807
      },
      {
        "sample_id": "mmlb-0541-ed4eb9e933",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0132:c0000",
          "2309.17421v2.pdf:p0136:c0000",
          "2309.17421v2.pdf:p0140:c0000"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0132:c0000",
          "2309.17421v2.pdf:p0136:c0000",
          "2309.17421v2.pdf:p0140:c0000"
        ],
        "accepted_pages": [
          133,
          137,
          141
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 927
      },
      {
        "sample_id": "mmlb-0542-1131ddb429",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0119:c0000",
          "2309.17421v2.pdf:p0021:c0000",
          "2309.17421v2.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0119:c0000",
          "2309.17421v2.pdf:p0021:c0000",
          "2309.17421v2.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          21,
          22,
          120
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 992
      },
      {
        "sample_id": "mmlb-0543-7ba73069c8",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0129:c0000",
          "2309.17421v2.pdf:p0130:c0000",
          "2309.17421v2.pdf:p0128:c0000"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0129:c0000",
          "2309.17421v2.pdf:p0130:c0000",
          "2309.17421v2.pdf:p0128:c0000"
        ],
        "accepted_pages": [
          129,
          130,
          131
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 933
      },
      {
        "sample_id": "mmlb-0544-7f4c48d084",
        "selected_top3_chunk_ids": [
          "2309.17421v2.pdf:p0116:c0000",
          "2309.17421v2.pdf:p0117:c0000",
          "2309.17421v2.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "2309.17421v2.pdf:p0116:c0000",
          "2309.17421v2.pdf:p0117:c0000",
          "2309.17421v2.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6,
          117,
          118
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 573
      },
      {
        "sample_id": "mmlb-0545-23af7159da",
        "selected_top3_chunk_ids": [
          "2005.12872v3.pdf:p0025:c0001",
          "2005.12872v3.pdf:p0024:c0000",
          "2005.12872v3.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "2005.12872v3.pdf:p0025:c0001",
          "2005.12872v3.pdf:p0024:c0000",
          "2005.12872v3.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6,
          25,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 866
      },
      {
        "sample_id": "mmlb-0546-7fce6d09ac",
        "selected_top3_chunk_ids": [
          "2005.12872v3.pdf:p0024:c0000",
          "2005.12872v3.pdf:p0023:c0000",
          "2005.12872v3.pdf:p0023:c0001"
        ],
        "accepted_chunk_ids": [
          "2005.12872v3.pdf:p0024:c0000",
          "2005.12872v3.pdf:p0023:c0000",
          "2005.12872v3.pdf:p0023:c0001"
        ],
        "accepted_pages": [
          24,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 830
      },
      {
        "sample_id": "mmlb-0547-d94b321aa2",
        "selected_top3_chunk_ids": [
          "2005.12872v3.pdf:p0012:c0000",
          "2005.12872v3.pdf:p0011:c0001",
          "2005.12872v3.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "2005.12872v3.pdf:p0012:c0000",
          "2005.12872v3.pdf:p0011:c0001",
          "2005.12872v3.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          10,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0549-df23d7e653",
        "selected_top3_chunk_ids": [
          "2005.12872v3.pdf:p0021:c0000",
          "2005.12872v3.pdf:p0010:c0000",
          "2005.12872v3.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "2005.12872v3.pdf:p0021:c0000",
          "2005.12872v3.pdf:p0010:c0000",
          "2005.12872v3.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6,
          11,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0550-f8cc9674b1",
        "selected_top3_chunk_ids": [
          "2005.12872v3.pdf:p0021:c0000",
          "2005.12872v3.pdf:p0009:c0001",
          "2005.12872v3.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "2005.12872v3.pdf:p0021:c0000",
          "2005.12872v3.pdf:p0009:c0001",
          "2005.12872v3.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0551-2927e5a969",
        "selected_top3_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0042:c0000",
          "StudentSupport_Guidebook.pdf:p0016:c0001",
          "StudentSupport_Guidebook.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0042:c0000",
          "StudentSupport_Guidebook.pdf:p0016:c0001",
          "StudentSupport_Guidebook.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          17,
          20,
          43
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 986
      },
      {
        "sample_id": "mmlb-0553-65e7af5e2e",
        "selected_top3_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0042:c0000",
          "StudentSupport_Guidebook.pdf:p0043:c0000",
          "StudentSupport_Guidebook.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0042:c0000",
          "StudentSupport_Guidebook.pdf:p0043:c0000",
          "StudentSupport_Guidebook.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          43,
          44
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0554-7402658c7f",
        "selected_top3_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0027:c0000",
          "StudentSupport_Guidebook.pdf:p0026:c0000",
          "StudentSupport_Guidebook.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0027:c0000",
          "StudentSupport_Guidebook.pdf:p0026:c0000",
          "StudentSupport_Guidebook.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          27,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1015
      },
      {
        "sample_id": "mmlb-0555-4eb7e7d723",
        "selected_top3_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0034:c0000",
          "StudentSupport_Guidebook.pdf:p0018:c0000",
          "StudentSupport_Guidebook.pdf:p0033:c0000"
        ],
        "accepted_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0034:c0000",
          "StudentSupport_Guidebook.pdf:p0018:c0000",
          "StudentSupport_Guidebook.pdf:p0033:c0000"
        ],
        "accepted_pages": [
          19,
          34,
          35
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 904
      },
      {
        "sample_id": "mmlb-0556-043416f504",
        "selected_top3_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0012:c0001",
          "StudentSupport_Guidebook.pdf:p0034:c0000",
          "StudentSupport_Guidebook.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "StudentSupport_Guidebook.pdf:p0012:c0001",
          "StudentSupport_Guidebook.pdf:p0034:c0000",
          "StudentSupport_Guidebook.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          13,
          35
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 706
      },
      {
        "sample_id": "mmlb-0557-6e57ff591b",
        "selected_top3_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0359:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0348:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0370:c0001"
        ],
        "accepted_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0359:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0348:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0370:c0001"
        ],
        "accepted_pages": [
          349,
          360,
          371
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 765
      },
      {
        "sample_id": "mmlb-0558-fb24189ac5",
        "selected_top3_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0335:c0000",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0467:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0318:c0000"
        ],
        "accepted_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0335:c0000",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0467:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0318:c0000"
        ],
        "accepted_pages": [
          319,
          336,
          468
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 904
      },
      {
        "sample_id": "mmlb-0560-a7aa875f48",
        "selected_top3_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0074:c0000",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0003:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0248:c0001"
        ],
        "accepted_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0074:c0000",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0003:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0248:c0001"
        ],
        "accepted_pages": [
          4,
          75,
          249
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 664
      },
      {
        "sample_id": "mmlb-0561-486a51c65a",
        "selected_top3_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0228:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0229:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0230:c0001"
        ],
        "accepted_chunk_ids": [
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0228:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0229:c0001",
          "mmdetection-readthedocs-io-en-v2.18.0.pdf:p0230:c0001"
        ],
        "accepted_pages": [
          229,
          230,
          231
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 662
      },
      {
        "sample_id": "mmlb-0562-f4020e067d",
        "selected_top3_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0010:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0011:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0010:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0011:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          11,
          12,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0564-4dba66b366",
        "selected_top3_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0015:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0009:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0015:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0009:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          10,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0566-9222ec1b03",
        "selected_top3_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0027:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0026:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0018:c0001"
        ],
        "accepted_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0027:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0026:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0018:c0001"
        ],
        "accepted_pages": [
          19,
          27,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 800
      },
      {
        "sample_id": "mmlb-0567-c10dd21344",
        "selected_top3_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0017:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0016:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0018:c0001"
        ],
        "accepted_chunk_ids": [
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0017:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0016:c0000",
          "12-15-15-ISIS-and-terrorism-release-final.pdf:p0018:c0001"
        ],
        "accepted_pages": [
          17,
          18,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 972
      },
      {
        "sample_id": "mmlb-0568-3005b120e8",
        "selected_top3_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0043:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0043:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0009:c0001"
        ],
        "accepted_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0043:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0043:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0009:c0001"
        ],
        "accepted_pages": [
          10,
          44
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 890
      },
      {
        "sample_id": "mmlb-0570-f81956b965",
        "selected_top3_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0014:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0082:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0081:c0000"
        ],
        "accepted_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0014:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0082:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0081:c0000"
        ],
        "accepted_pages": [
          15,
          82,
          83
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0571-43d5275b54",
        "selected_top3_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0008:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0058:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0069:c0000"
        ],
        "accepted_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0008:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0058:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0069:c0000"
        ],
        "accepted_pages": [
          9,
          59,
          70
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0573-c35945a348",
        "selected_top3_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0037:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0037:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0023:c0001"
        ],
        "accepted_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0037:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0037:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0023:c0001"
        ],
        "accepted_pages": [
          24,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 811
      },
      {
        "sample_id": "mmlb-0575-f14ffa24e2",
        "selected_top3_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0056:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0028:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0017:c0001"
        ],
        "accepted_chunk_ids": [
          "PS_2018.01.09_STEM_FINAL.pdf:p0056:c0001",
          "PS_2018.01.09_STEM_FINAL.pdf:p0028:c0000",
          "PS_2018.01.09_STEM_FINAL.pdf:p0017:c0001"
        ],
        "accepted_pages": [
          18,
          29,
          57
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 823
      },
      {
        "sample_id": "mmlb-0576-b6c083ed63",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0007:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0008:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0007:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0008:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0578-cd02471006",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0018:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0010:c0001"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0018:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0010:c0001"
        ],
        "accepted_pages": [
          1,
          11,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0579-e8cb635113",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0017:c0002",
          "e639029d16094ea71d964e2fb953952b.pdf:p0019:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0017:c0002",
          "e639029d16094ea71d964e2fb953952b.pdf:p0019:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          18,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 814
      },
      {
        "sample_id": "mmlb-0580-afb2cd3e25",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0013:c0002",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0013:c0002",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001",
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 819
      },
      {
        "sample_id": "mmlb-0581-940aa5d5fa",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0011:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0000:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0011:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          1,
          3,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0582-404a6485bb",
        "selected_top3_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0004:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0006:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "e639029d16094ea71d964e2fb953952b.pdf:p0004:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0006:c0000",
          "e639029d16094ea71d964e2fb953952b.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          5,
          6,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0583-3946cf0e53",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0001",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0001",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          3
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0585-a7c9abac2c",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0013:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0013:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 699
      },
      {
        "sample_id": "mmlb-0587-73c0af5be4",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0000:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0009:c0001"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0000:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0009:c0001"
        ],
        "accepted_pages": [
          1,
          10,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 843
      },
      {
        "sample_id": "mmlb-0588-e04e4e8468",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0013:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0013:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0014:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 764
      },
      {
        "sample_id": "mmlb-0590-bd65aa10e7",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          2,
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0592-6b712fa375",
        "selected_top3_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0001",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0001:c0000",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0001",
          "a5879805d70c854ea4361e43a84e3bb2.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          2,
          3
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0593-39d8bd5f95",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0001:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0001:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          1,
          2,
          3
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 135
      },
      {
        "sample_id": "mmlb-0594-c97185b7f6",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          1,
          2,
          3
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 135
      },
      {
        "sample_id": "mmlb-0595-fbcb1dcd82",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0009:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0009:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 137
      },
      {
        "sample_id": "mmlb-0597-1c215620a5",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0004:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0004:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0002:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 137
      },
      {
        "sample_id": "mmlb-0598-6ed880624c",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0015:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0015:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 141
      },
      {
        "sample_id": "mmlb-0600-7206026d7f",
        "selected_top3_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0015:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0014:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0015:c0000",
          "3276a5b991c49cf5f9a4af0f7d6fce67.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 141
      },
      {
        "sample_id": "mmlb-0601-e9084cbdb3",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0603-c211b0d98e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0605-b4e6330fa2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0607-3bef4bc392",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0609-176a238dbf",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0611-fda9bc22ca",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0613-490cc48e01",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0614-ba7c3a74f2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0616-6db91df31f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0618-65fc03a092",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0619-cf79ecc143",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0620-99ac3e15cf",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0621-77d250ea80",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0622-6f8031cbd2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0623-999b90a11f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0625-fcb9eb0062",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0626-73e24b9ce4",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0004:c0000",
          "2023.findings-emnlp.248.pdf:p0005:c0001",
          "2023.findings-emnlp.248.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0004:c0000",
          "2023.findings-emnlp.248.pdf:p0005:c0001",
          "2023.findings-emnlp.248.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          5,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0628-31f618c988",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0000:c0002",
          "2023.findings-emnlp.248.pdf:p0005:c0000",
          "2023.findings-emnlp.248.pdf:p0007:c0002"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0000:c0002",
          "2023.findings-emnlp.248.pdf:p0005:c0000",
          "2023.findings-emnlp.248.pdf:p0007:c0002"
        ],
        "accepted_pages": [
          1,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 780
      },
      {
        "sample_id": "mmlb-0630-f803c27797",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0013:c0001",
          "2023.findings-emnlp.248.pdf:p0008:c0002",
          "2023.findings-emnlp.248.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0013:c0001",
          "2023.findings-emnlp.248.pdf:p0008:c0002",
          "2023.findings-emnlp.248.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          9,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0631-3f79c26f78",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0007:c0000",
          "2023.findings-emnlp.248.pdf:p0006:c0000",
          "2023.findings-emnlp.248.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0007:c0000",
          "2023.findings-emnlp.248.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          8
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0632-8be8533249",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0001:c0001",
          "2023.findings-emnlp.248.pdf:p0004:c0000",
          "2023.findings-emnlp.248.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0001:c0001",
          "2023.findings-emnlp.248.pdf:p0004:c0000",
          "2023.findings-emnlp.248.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          2,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0633-50f7327edf",
        "selected_top3_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0005:c0001",
          "2023.findings-emnlp.248.pdf:p0001:c0001",
          "2023.findings-emnlp.248.pdf:p0005:c0002"
        ],
        "accepted_chunk_ids": [
          "2023.findings-emnlp.248.pdf:p0005:c0001",
          "2023.findings-emnlp.248.pdf:p0001:c0001",
          "2023.findings-emnlp.248.pdf:p0005:c0002"
        ],
        "accepted_pages": [
          2,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0634-7170bf3648",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0006:c0002",
          "2023.acl-long.386.pdf:p0002:c0002",
          "2023.acl-long.386.pdf:p0000:c0002"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0006:c0002",
          "2023.acl-long.386.pdf:p0002:c0002",
          "2023.acl-long.386.pdf:p0000:c0002"
        ],
        "accepted_pages": [
          1,
          3,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 823
      },
      {
        "sample_id": "mmlb-0636-a95f793921",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0022:c0000",
          "2023.acl-long.386.pdf:p0004:c0002",
          "2023.acl-long.386.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0022:c0000",
          "2023.acl-long.386.pdf:p0004:c0002",
          "2023.acl-long.386.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          5,
          8,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0637-280fa3aeef",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0004:c0002",
          "2023.acl-long.386.pdf:p0013:c0001",
          "2023.acl-long.386.pdf:p0022:c0000"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0004:c0002",
          "2023.acl-long.386.pdf:p0013:c0001",
          "2023.acl-long.386.pdf:p0022:c0000"
        ],
        "accepted_pages": [
          5,
          14,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0639-3dcc8c5fee",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0007:c0001",
          "2023.acl-long.386.pdf:p0007:c0002",
          "2023.acl-long.386.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0007:c0001",
          "2023.acl-long.386.pdf:p0007:c0002",
          "2023.acl-long.386.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0641-40b67366dc",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0007:c0002",
          "2023.acl-long.386.pdf:p0005:c0001",
          "2023.acl-long.386.pdf:p0006:c0002"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0007:c0002",
          "2023.acl-long.386.pdf:p0005:c0001",
          "2023.acl-long.386.pdf:p0006:c0002"
        ],
        "accepted_pages": [
          6,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 960
      },
      {
        "sample_id": "mmlb-0642-dc221c4529",
        "selected_top3_chunk_ids": [
          "2023.acl-long.386.pdf:p0006:c0000",
          "2023.acl-long.386.pdf:p0005:c0001",
          "2023.acl-long.386.pdf:p0006:c0002"
        ],
        "accepted_chunk_ids": [
          "2023.acl-long.386.pdf:p0006:c0000",
          "2023.acl-long.386.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6,
          7
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0643-6c21746311",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0008:c0000",
          "tacl_a_00660.pdf:p0007:c0002"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0008:c0000",
          "tacl_a_00660.pdf:p0007:c0002"
        ],
        "accepted_pages": [
          5,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 936
      },
      {
        "sample_id": "mmlb-0645-9edc6e4e8f",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0006:c0002",
          "tacl_a_00660.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0006:c0002",
          "tacl_a_00660.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          5,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 773
      },
      {
        "sample_id": "mmlb-0647-8370047b19",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0008:c0000",
          "tacl_a_00660.pdf:p0003:c0002"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0008:c0000",
          "tacl_a_00660.pdf:p0003:c0002"
        ],
        "accepted_pages": [
          4,
          5,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 727
      },
      {
        "sample_id": "mmlb-0648-658522e3d6",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0001:c0000",
          "tacl_a_00660.pdf:p0011:c0002"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0001:c0000",
          "tacl_a_00660.pdf:p0011:c0002"
        ],
        "accepted_pages": [
          2,
          5,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 961
      },
      {
        "sample_id": "mmlb-0649-09a7be7785",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0022:c0001",
          "tacl_a_00660.pdf:p0014:c0000",
          "tacl_a_00660.pdf:p0015:c0001"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0022:c0001",
          "tacl_a_00660.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          15,
          23
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0650-ff581409f0",
        "selected_top3_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0005:c0002",
          "tacl_a_00660.pdf:p0007:c0002"
        ],
        "accepted_chunk_ids": [
          "tacl_a_00660.pdf:p0004:c0003",
          "tacl_a_00660.pdf:p0005:c0002",
          "tacl_a_00660.pdf:p0007:c0002"
        ],
        "accepted_pages": [
          5,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 962
      },
      {
        "sample_id": "mmlb-0651-f998385533",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0653-ea3ac8fc43",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0655-f238342957",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0656-3600923575",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0657-792d96a44b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0658-6feebc4ef9",
        "selected_top3_chunk_ids": [
          "DSA-278777.pdf:p0002:c0000",
          "DSA-278777.pdf:p0005:c0000",
          "DSA-278777.pdf:p0008:c0001"
        ],
        "accepted_chunk_ids": [
          "DSA-278777.pdf:p0002:c0000",
          "DSA-278777.pdf:p0005:c0000",
          "DSA-278777.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          3,
          6,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0659-34bba9c5a8",
        "selected_top3_chunk_ids": [
          "DSA-278777.pdf:p0007:c0001",
          "DSA-278777.pdf:p0003:c0001",
          "DSA-278777.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "DSA-278777.pdf:p0007:c0001",
          "DSA-278777.pdf:p0003:c0001",
          "DSA-278777.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0661-93d77d483d",
        "selected_top3_chunk_ids": [
          "DSA-278777.pdf:p0013:c0001",
          "DSA-278777.pdf:p0019:c0000",
          "DSA-278777.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "DSA-278777.pdf:p0013:c0001",
          "DSA-278777.pdf:p0019:c0000",
          "DSA-278777.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0662-a068853e9a",
        "selected_top3_chunk_ids": [
          "DSA-278777.pdf:p0013:c0001",
          "DSA-278777.pdf:p0016:c0001",
          "DSA-278777.pdf:p0017:c0001"
        ],
        "accepted_chunk_ids": [
          "DSA-278777.pdf:p0013:c0001",
          "DSA-278777.pdf:p0016:c0001",
          "DSA-278777.pdf:p0017:c0001"
        ],
        "accepted_pages": [
          14,
          17,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 856
      },
      {
        "sample_id": "mmlb-0663-d7b951bdbc",
        "selected_top3_chunk_ids": [
          "DSA-278777.pdf:p0002:c0000",
          "DSA-278777.pdf:p0002:c0001",
          "DSA-278777.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "DSA-278777.pdf:p0002:c0000",
          "DSA-278777.pdf:p0002:c0001",
          "DSA-278777.pdf:p0006:c0001"
        ],
        "accepted_pages": [
          3,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0664-0d81cac329",
        "selected_top3_chunk_ids": [
          "owners-manual-2170416.pdf:p0004:c0000",
          "owners-manual-2170416.pdf:p0010:c0000",
          "owners-manual-2170416.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "owners-manual-2170416.pdf:p0004:c0000",
          "owners-manual-2170416.pdf:p0010:c0000",
          "owners-manual-2170416.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          5,
          11,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 709
      },
      {
        "sample_id": "mmlb-0666-24257e6940",
        "selected_top3_chunk_ids": [
          "owners-manual-2170416.pdf:p0007:c0000",
          "owners-manual-2170416.pdf:p0006:c0000",
          "owners-manual-2170416.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "owners-manual-2170416.pdf:p0007:c0000",
          "owners-manual-2170416.pdf:p0006:c0000",
          "owners-manual-2170416.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 915
      },
      {
        "sample_id": "mmlb-0667-2d33300a99",
        "selected_top3_chunk_ids": [
          "owners-manual-2170416.pdf:p0009:c0000",
          "owners-manual-2170416.pdf:p0013:c0000",
          "owners-manual-2170416.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "owners-manual-2170416.pdf:p0009:c0000",
          "owners-manual-2170416.pdf:p0013:c0000",
          "owners-manual-2170416.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          10,
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 833
      },
      {
        "sample_id": "mmlb-0668-ba31e4b453",
        "selected_top3_chunk_ids": [
          "owners-manual-2170416.pdf:p0016:c0000",
          "owners-manual-2170416.pdf:p0010:c0000",
          "owners-manual-2170416.pdf:p0026:c0000"
        ],
        "accepted_chunk_ids": [
          "owners-manual-2170416.pdf:p0016:c0000",
          "owners-manual-2170416.pdf:p0010:c0000",
          "owners-manual-2170416.pdf:p0026:c0000"
        ],
        "accepted_pages": [
          11,
          17,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 843
      },
      {
        "sample_id": "mmlb-0669-12913e2a75",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0003:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0003:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          4,
          21,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 855
      },
      {
        "sample_id": "mmlb-0671-878ba932a0",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0023:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0019:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0023:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0019:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          20,
          21,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 454
      },
      {
        "sample_id": "mmlb-0673-a7fca58301",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          16,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0674-21a94c4e6c",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0018:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0008:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0018:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0008:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0026:c0001"
        ],
        "accepted_pages": [
          9,
          19,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 928
      },
      {
        "sample_id": "mmlb-0675-c8440c403e",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0014:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0004:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0014:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0004:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          5,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0676-71acbc0278",
        "selected_top3_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0014:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0014:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0015:c0000",
          "Campaign_038_Introducing_AC_Whitepaper_v5e.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0677-75250160bd",
        "selected_top3_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0014:c0000",
          "ISEP_student_handbook_2020.pdf:p0001:c0000",
          "ISEP_student_handbook_2020.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0014:c0000",
          "ISEP_student_handbook_2020.pdf:p0001:c0000",
          "ISEP_student_handbook_2020.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0680-837a5676b9",
        "selected_top3_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0002:c0000",
          "ISEP_student_handbook_2020.pdf:p0001:c0000",
          "ISEP_student_handbook_2020.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0002:c0000",
          "ISEP_student_handbook_2020.pdf:p0001:c0000",
          "ISEP_student_handbook_2020.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0681-562224f15a",
        "selected_top3_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0008:c0001",
          "ISEP_student_handbook_2020.pdf:p0009:c0000",
          "ISEP_student_handbook_2020.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0008:c0001",
          "ISEP_student_handbook_2020.pdf:p0009:c0000",
          "ISEP_student_handbook_2020.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          9,
          10,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0682-6f1ec7a66c",
        "selected_top3_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0012:c0000",
          "ISEP_student_handbook_2020.pdf:p0011:c0000",
          "ISEP_student_handbook_2020.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "ISEP_student_handbook_2020.pdf:p0012:c0000",
          "ISEP_student_handbook_2020.pdf:p0011:c0000",
          "ISEP_student_handbook_2020.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0683-1e89718a7d",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0033:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0033:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          34
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0684-2e48b4cf9d",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0009:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0014:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0038:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0009:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0014:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0038:c0000"
        ],
        "accepted_pages": [
          10,
          15,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0686-ea678500df",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0043:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0044:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0043:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0044:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          44,
          45
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0687-dbd6251f69",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0028:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0027:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0028:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0027:c0000"
        ],
        "accepted_pages": [
          28,
          29
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0688-69a563601a",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0033:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0026:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0033:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          34
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0689-6c4b023c39",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0011:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0007:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0011:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0007:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          8,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0690-8692db1686",
        "selected_top3_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0011:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0007:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "11-21-16-Updated-Post-Election-Release.pdf:p0011:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0007:c0000",
          "11-21-16-Updated-Post-Election-Release.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 926
      },
      {
        "sample_id": "mmlb-0691-9343f682ce",
        "selected_top3_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0020:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0021:c0001",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0020:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0021:c0001",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          21,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 800
      },
      {
        "sample_id": "mmlb-0692-0a51789ef2",
        "selected_top3_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0007:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0007:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          7,
          8,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0693-4998c088cc",
        "selected_top3_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0014:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0008:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0014:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0008:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          9,
          12,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1012
      },
      {
        "sample_id": "mmlb-0694-765543370a",
        "selected_top3_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0019:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0018:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0019:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0018:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          5,
          19,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 967
      },
      {
        "sample_id": "mmlb-0696-0c2710a890",
        "selected_top3_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0001",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0009:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0001",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0009:c0000",
          "PP_2020.08.06_COVID-19-Restrictions_FINAL-1.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 959
      },
      {
        "sample_id": "mmlb-0700-d27e1ef0cf",
        "selected_top3_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0005:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0005:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          5,
          6,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0702-b4df734b99",
        "selected_top3_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0009:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0013:c0001"
        ],
        "accepted_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0009:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0013:c0001"
        ],
        "accepted_pages": [
          10,
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 820
      },
      {
        "sample_id": "mmlb-0703-bc9a228cd6",
        "selected_top3_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0005:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0005:c0002",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0012:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          5,
          6,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0704-4d142faf96",
        "selected_top3_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0010:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0010:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0000",
          "7c3f6204b3241f142f0f8eb8e1fefe7a.pdf:p0004:c0002"
        ],
        "accepted_pages": [
          5,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0705-4b0d814f7b",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0008:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0013:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0008:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0013:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          9,
          12,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0707-226b924a7c",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0002",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0007:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0002",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0007:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0708-4475cf7bc7",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0006:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0709-35b2adee64",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0017:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0005",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0016:c0002"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0017:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0005",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0016:c0002"
        ],
        "accepted_pages": [
          2,
          17,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 977
      },
      {
        "sample_id": "mmlb-0710-fc4c7923fb",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0006",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0003",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0006",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0003",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          2,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 569
      },
      {
        "sample_id": "mmlb-0711-27358e69b1",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0008:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0013:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0008:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0013:c0000",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          9,
          14,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0712-baa255d271",
        "selected_top3_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0000:c0004",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0000:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "f1f5242528411b262be447e61e2eb10f.pdf:p0000:c0004",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0000:c0001",
          "f1f5242528411b262be447e61e2eb10f.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          1,
          2
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 290
      },
      {
        "sample_id": "mmlb-0713-57a21df625",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          5,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0714-76bfdbbe20",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0003:c0002",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0001"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0003:c0002",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0001"
        ],
        "accepted_pages": [
          4,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0715-7e22329f66",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0716-adde553d8e",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0717-da8a424f1a",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0011:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0005:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0011:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0005:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          6,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0718-2bc58c429d",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0011:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0010:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0001"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0011:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0010:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          11,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0719-95d85f6adb",
        "selected_top3_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0014:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0013:c0001",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0014:c0000",
          "936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1013
      },
      {
        "sample_id": "mmlb-0720-aa36a4e159",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0721-8968bd9747",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0722-f3b60fb44a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0724-a3948202fc",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0725-b04393a6b6",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0726-16cf81054e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0727-52bed13991",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0729-9cde371a3b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0731-e51cfec2e7",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0732-aaf8c13763",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0733-a6f7fdb170",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0735-1a1efb30e9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0736-875521615d",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0737-fcd30f2d6d",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0739-17e23ae2f5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0740-d62cec21b6",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0741-9c12e7ddf4",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0743-53defd7c56",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0744-959136e5ee",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0746-ff5e5582ab",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0748-6087659ca5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0749-9808c38458",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0750-099dd71657",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0751-168cafa5d7",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0753-e269a7d33c",
        "selected_top3_chunk_ids": [
          "2306.05425v1.pdf:p0021:c0000",
          "2306.05425v1.pdf:p0019:c0002",
          "2306.05425v1.pdf:p0019:c0001"
        ],
        "accepted_chunk_ids": [
          "2306.05425v1.pdf:p0021:c0000",
          "2306.05425v1.pdf:p0019:c0002",
          "2306.05425v1.pdf:p0019:c0001"
        ],
        "accepted_pages": [
          20,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0755-717c077b26",
        "selected_top3_chunk_ids": [
          "2306.05425v1.pdf:p0004:c0001",
          "2306.05425v1.pdf:p0006:c0000",
          "2306.05425v1.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "2306.05425v1.pdf:p0004:c0001",
          "2306.05425v1.pdf:p0006:c0000",
          "2306.05425v1.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          5,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0756-dcad811af7",
        "selected_top3_chunk_ids": [
          "2306.05425v1.pdf:p0004:c0000",
          "2306.05425v1.pdf:p0004:c0001",
          "2306.05425v1.pdf:p0010:c0001"
        ],
        "accepted_chunk_ids": [
          "2306.05425v1.pdf:p0004:c0000",
          "2306.05425v1.pdf:p0004:c0001",
          "2306.05425v1.pdf:p0010:c0001"
        ],
        "accepted_pages": [
          5,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0757-62f65c14d5",
        "selected_top3_chunk_ids": [
          "2306.05425v1.pdf:p0009:c0002",
          "2306.05425v1.pdf:p0002:c0002",
          "2306.05425v1.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "2306.05425v1.pdf:p0009:c0002",
          "2306.05425v1.pdf:p0002:c0002",
          "2306.05425v1.pdf:p0007:c0001"
        ],
        "accepted_pages": [
          3,
          8,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 476
      },
      {
        "sample_id": "mmlb-0759-dc2743f4c0",
        "selected_top3_chunk_ids": [
          "2306.05425v1.pdf:p0015:c0001",
          "2306.05425v1.pdf:p0004:c0000",
          "2306.05425v1.pdf:p0003:c0002"
        ],
        "accepted_chunk_ids": [
          "2306.05425v1.pdf:p0015:c0001",
          "2306.05425v1.pdf:p0004:c0000",
          "2306.05425v1.pdf:p0003:c0002"
        ],
        "accepted_pages": [
          4,
          5,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 965
      },
      {
        "sample_id": "mmlb-0762-4957ac8c10",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0022:c0000",
          "2210.02442v1.pdf:p0006:c0001",
          "2210.02442v1.pdf:p0020:c0000"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0022:c0000",
          "2210.02442v1.pdf:p0006:c0001",
          "2210.02442v1.pdf:p0020:c0000"
        ],
        "accepted_pages": [
          7,
          21,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 931
      },
      {
        "sample_id": "mmlb-0763-68c615d891",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0020:c0000",
          "2210.02442v1.pdf:p0018:c0000",
          "2210.02442v1.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0020:c0000",
          "2210.02442v1.pdf:p0018:c0000",
          "2210.02442v1.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          19,
          20,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0765-29e441c9f3",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0015:c0000",
          "2210.02442v1.pdf:p0018:c0000",
          "2210.02442v1.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0015:c0000",
          "2210.02442v1.pdf:p0018:c0000",
          "2210.02442v1.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          16,
          17,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0766-012db4d16f",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0012:c0000",
          "2210.02442v1.pdf:p0022:c0000",
          "2210.02442v1.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0012:c0000",
          "2210.02442v1.pdf:p0022:c0000",
          "2210.02442v1.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          13,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0767-a1176a785f",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0012:c0000",
          "2210.02442v1.pdf:p0015:c0000",
          "2210.02442v1.pdf:p0018:c0001"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0012:c0000",
          "2210.02442v1.pdf:p0015:c0000",
          "2210.02442v1.pdf:p0018:c0001"
        ],
        "accepted_pages": [
          13,
          16,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0769-cff13433dc",
        "selected_top3_chunk_ids": [
          "2210.02442v1.pdf:p0021:c0000",
          "2210.02442v1.pdf:p0003:c0001",
          "2210.02442v1.pdf:p0022:c0000"
        ],
        "accepted_chunk_ids": [
          "2210.02442v1.pdf:p0021:c0000",
          "2210.02442v1.pdf:p0003:c0001",
          "2210.02442v1.pdf:p0022:c0000"
        ],
        "accepted_pages": [
          4,
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 944
      },
      {
        "sample_id": "mmlb-0771-c71db64c13",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0012:c0001",
          "2405.09818v1.pdf:p0023:c0001",
          "2405.09818v1.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0012:c0001",
          "2405.09818v1.pdf:p0023:c0001",
          "2405.09818v1.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          13,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 914
      },
      {
        "sample_id": "mmlb-0772-a076aa03fd",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0003:c0001",
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0003:c0001",
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          4,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 857
      },
      {
        "sample_id": "mmlb-0774-3589ed0605",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0016:c0000",
          "2405.09818v1.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0016:c0000",
          "2405.09818v1.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          9,
          10,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0775-2eadfd6058",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0006:c0002",
          "2405.09818v1.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0009:c0001",
          "2405.09818v1.pdf:p0006:c0002",
          "2405.09818v1.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 811
      },
      {
        "sample_id": "mmlb-0776-0bcfcbd9c5",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0005:c0001",
          "2405.09818v1.pdf:p0020:c0001",
          "2405.09818v1.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0005:c0001",
          "2405.09818v1.pdf:p0020:c0001"
        ],
        "accepted_pages": [
          6,
          21
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0778-7595d5f4cb",
        "selected_top3_chunk_ids": [
          "2405.09818v1.pdf:p0005:c0000",
          "2405.09818v1.pdf:p0005:c0001",
          "2405.09818v1.pdf:p0006:c0001"
        ],
        "accepted_chunk_ids": [
          "2405.09818v1.pdf:p0005:c0000",
          "2405.09818v1.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0779-e74f6a63d3",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0092:c0000",
          "Sinopolis-Chengdu.pdf:p0000:c0000",
          "Sinopolis-Chengdu.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0092:c0000",
          "Sinopolis-Chengdu.pdf:p0000:c0000",
          "Sinopolis-Chengdu.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          1,
          42,
          93
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 635
      },
      {
        "sample_id": "mmlb-0781-064bab9019",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0005:c0000",
          "Sinopolis-Chengdu.pdf:p0050:c0000",
          "Sinopolis-Chengdu.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0005:c0000",
          "Sinopolis-Chengdu.pdf:p0050:c0000",
          "Sinopolis-Chengdu.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          6,
          51
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 729
      },
      {
        "sample_id": "mmlb-0782-156f9aa7e9",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0012:c0000",
          "Sinopolis-Chengdu.pdf:p0009:c0000",
          "Sinopolis-Chengdu.pdf:p0062:c0000"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0012:c0000",
          "Sinopolis-Chengdu.pdf:p0009:c0000",
          "Sinopolis-Chengdu.pdf:p0062:c0000"
        ],
        "accepted_pages": [
          10,
          13,
          63
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0783-a7d259b6c2",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0014:c0000",
          "Sinopolis-Chengdu.pdf:p0066:c0000",
          "Sinopolis-Chengdu.pdf:p0062:c0000"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0014:c0000",
          "Sinopolis-Chengdu.pdf:p0066:c0000",
          "Sinopolis-Chengdu.pdf:p0062:c0000"
        ],
        "accepted_pages": [
          15,
          63,
          67
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 813
      },
      {
        "sample_id": "mmlb-0784-fbf41d5b89",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0027:c0000",
          "Sinopolis-Chengdu.pdf:p0025:c0000",
          "Sinopolis-Chengdu.pdf:p0024:c0001"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0027:c0000",
          "Sinopolis-Chengdu.pdf:p0025:c0000",
          "Sinopolis-Chengdu.pdf:p0024:c0001"
        ],
        "accepted_pages": [
          25,
          26,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 906
      },
      {
        "sample_id": "mmlb-0785-4f55e41464",
        "selected_top3_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0039:c0000",
          "Sinopolis-Chengdu.pdf:p0033:c0000",
          "Sinopolis-Chengdu.pdf:p0040:c0000"
        ],
        "accepted_chunk_ids": [
          "Sinopolis-Chengdu.pdf:p0039:c0000",
          "Sinopolis-Chengdu.pdf:p0033:c0000",
          "Sinopolis-Chengdu.pdf:p0040:c0000"
        ],
        "accepted_pages": [
          34,
          40,
          41
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0786-5daf1bc126",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0003:c0000",
          "san-francisco-11-contents.pdf:p0038:c0001",
          "san-francisco-11-contents.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0003:c0000",
          "san-francisco-11-contents.pdf:p0038:c0001",
          "san-francisco-11-contents.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          4,
          5,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0787-040fa13f29",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0007:c0000",
          "san-francisco-11-contents.pdf:p0008:c0000",
          "san-francisco-11-contents.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0007:c0000",
          "san-francisco-11-contents.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0788-78210895e8",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0001:c0000",
          "san-francisco-11-contents.pdf:p0005:c0000",
          "san-francisco-11-contents.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0001:c0000",
          "san-francisco-11-contents.pdf:p0005:c0000",
          "san-francisco-11-contents.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          2,
          6,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0790-cd93e680ba",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0005:c0000",
          "san-francisco-11-contents.pdf:p0001:c0000",
          "san-francisco-11-contents.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0005:c0000",
          "san-francisco-11-contents.pdf:p0001:c0000",
          "san-francisco-11-contents.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          2,
          6,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0791-50b4edc048",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0033:c0000",
          "san-francisco-11-contents.pdf:p0032:c0000",
          "san-francisco-11-contents.pdf:p0025:c0001"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0033:c0000",
          "san-francisco-11-contents.pdf:p0032:c0000",
          "san-francisco-11-contents.pdf:p0025:c0001"
        ],
        "accepted_pages": [
          26,
          33,
          34
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0793-802d85c5d9",
        "selected_top3_chunk_ids": [
          "san-francisco-11-contents.pdf:p0002:c0000",
          "san-francisco-11-contents.pdf:p0014:c0000",
          "san-francisco-11-contents.pdf:p0032:c0000"
        ],
        "accepted_chunk_ids": [
          "san-francisco-11-contents.pdf:p0002:c0000",
          "san-francisco-11-contents.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          3,
          15
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0795-e47fc74e94",
        "selected_top3_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0005:c0000",
          "BRO-GL-MMONEY.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0005:c0000",
          "BRO-GL-MMONEY.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 442
      },
      {
        "sample_id": "mmlb-0797-80f80373eb",
        "selected_top3_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0004:c0000",
          "BRO-GL-MMONEY.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0004:c0000",
          "BRO-GL-MMONEY.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          5,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 685
      },
      {
        "sample_id": "mmlb-0798-ec33804188",
        "selected_top3_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 467
      },
      {
        "sample_id": "mmlb-0799-0c829c5280",
        "selected_top3_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0006:c0000",
          "BRO-GL-MMONEY.pdf:p0007:c0000",
          "BRO-GL-MMONEY.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 568
      },
      {
        "sample_id": "mmlb-0800-f1165e7184",
        "selected_top3_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0009:c0000",
          "BRO-GL-MMONEY.pdf:p0008:c0000",
          "BRO-GL-MMONEY.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "BRO-GL-MMONEY.pdf:p0009:c0000",
          "BRO-GL-MMONEY.pdf:p0008:c0000",
          "BRO-GL-MMONEY.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          9,
          10,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 519
      },
      {
        "sample_id": "mmlb-0801-2b4505c143",
        "selected_top3_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0006:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0006:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          7,
          8,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 632
      },
      {
        "sample_id": "mmlb-0802-179c102f26",
        "selected_top3_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          10,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 475
      },
      {
        "sample_id": "mmlb-0803-7ab3ef0ae2",
        "selected_top3_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0015:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0019:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0015:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0019:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          16,
          17,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 358
      },
      {
        "sample_id": "mmlb-0805-5790c05f1d",
        "selected_top3_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0016:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          10,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 404
      },
      {
        "sample_id": "mmlb-0806-400615fd84",
        "selected_top3_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0006:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "transform-software-delivery-with-valueedge-brochure.pdf:p0006:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0009:c0000",
          "transform-software-delivery-with-valueedge-brochure.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 278
      },
      {
        "sample_id": "mmlb-0807-03be6e998a",
        "selected_top3_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0035:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0037:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0036:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0035:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0037:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0036:c0000"
        ],
        "accepted_pages": [
          36,
          37,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0810-9be987d0d6",
        "selected_top3_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0031:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0037:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0030:c0001"
        ],
        "accepted_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0031:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0037:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0030:c0001"
        ],
        "accepted_pages": [
          31,
          32,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 703
      },
      {
        "sample_id": "mmlb-0811-75d78665f9",
        "selected_top3_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0012:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0013:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0012:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0013:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          12,
          13,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0812-9147378e87",
        "selected_top3_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0057:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0060:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0057:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0060:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          12,
          58,
          61
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 758
      },
      {
        "sample_id": "mmlb-0813-60c8ea6936",
        "selected_top3_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0041:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0042:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0043:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2017.10.04_Automation_FINAL.pdf:p0041:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0042:c0000",
          "PI_2017.10.04_Automation_FINAL.pdf:p0043:c0000"
        ],
        "accepted_pages": [
          42,
          43,
          44
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0814-7c9e8a97ca",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0021:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0005:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0021:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0005:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0816-305d2570de",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0027:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0009:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0027:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0009:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0818-7eee2d4196",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0011:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0010:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0011:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0010:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          11,
          12,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 985
      },
      {
        "sample_id": "mmlb-0819-4b3966b728",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0008:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0014:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0008:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0014:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0012:c0000"
        ],
        "accepted_pages": [
          9,
          13,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0820-47bb060278",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0013:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0014:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0013:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0014:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          14,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0821-3c18d94f47",
        "selected_top3_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0020:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0020:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "PI_2018.11.19_algorithms_FINAL.pdf:p0020:c0000",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0020:c0001",
          "PI_2018.11.19_algorithms_FINAL.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1008
      },
      {
        "sample_id": "mmlb-0822-82465beb5e",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 814
      },
      {
        "sample_id": "mmlb-0823-2f5ea08b7a",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0010:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0001"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0010:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          7,
          9,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 878
      },
      {
        "sample_id": "mmlb-0824-fc2cc605cb",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0006:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0002:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          3,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 814
      },
      {
        "sample_id": "mmlb-0825-987e6ecf01",
        "selected_top3_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0015:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0014:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "698bba535087fa9a7f9009e172a7f763.pdf:p0015:c0000",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0014:c0001",
          "698bba535087fa9a7f9009e172a7f763.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          15,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0826-614dab0cb5",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          4,
          6
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 101
      },
      {
        "sample_id": "mmlb-0827-f998c6a769",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0010:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0010:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          4,
          6,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 114
      },
      {
        "sample_id": "mmlb-0828-bd7b803237",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0004:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0004:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          2,
          5,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 144
      },
      {
        "sample_id": "mmlb-0829-01838da4ab",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0012:c0002",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0016:c0000"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0012:c0002",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0016:c0000"
        ],
        "accepted_pages": [
          13,
          15,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1020
      },
      {
        "sample_id": "mmlb-0831-b4c124bede",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0015:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0003:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0012:c0002"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0015:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0003:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0012:c0002"
        ],
        "accepted_pages": [
          4,
          13,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 949
      },
      {
        "sample_id": "mmlb-0832-63039d365e",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0001:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0001:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          2,
          3,
          5
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0833-65b0488bb4",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          6,
          7,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0834-02ca99602f",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0002:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          3,
          7,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0835-220ded7a66",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0006:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0005:c0001",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0836-1202747576",
        "selected_top3_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0009:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0011:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0008:c0001"
        ],
        "accepted_chunk_ids": [
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0009:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0011:c0000",
          "f8d3a162ab9507e021d83dd109118b60.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9,
          10,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 947
      },
      {
        "sample_id": "mmlb-0837-2b7418efd2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0838-ce21f4c852",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0839-895707c924",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0840-79122aa2b0",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0841-2f8cd65bb9",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0843-30bb0c733f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0844-bc6606ae14",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0846-d862c06dbe",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0848-bf2dcc22af",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0850-547aa6a932",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0851-cf5bedfa48",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0852-975a04ad78",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0853-e59558c7cf",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0854-24c477300c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0855-ffe5db4bd0",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0856-00bcbb634e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0857-f37f119b7c",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0858-18fc3d03a7",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0859-05536bccfa",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0860-a7ce7f86ff",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0861-8b5d87ecd5",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0862-4d263559a2",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0864-9dee4575b4",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0865-29cbe6fc97",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0109:c0000",
          "2311.16502v3.pdf:p0111:c0001",
          "2311.16502v3.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0109:c0000",
          "2311.16502v3.pdf:p0111:c0001",
          "2311.16502v3.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          14,
          110,
          112
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0867-3e1f40ba98",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0102:c0001",
          "2311.16502v3.pdf:p0017:c0000",
          "2311.16502v3.pdf:p0111:c0000"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0102:c0001",
          "2311.16502v3.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          18,
          103
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0869-d8239c24ef",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0003:c0001",
          "2311.16502v3.pdf:p0000:c0000",
          "2311.16502v3.pdf:p0000:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0003:c0001",
          "2311.16502v3.pdf:p0000:c0000",
          "2311.16502v3.pdf:p0000:c0001"
        ],
        "accepted_pages": [
          1,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0871-9154589719",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0007:c0001",
          "2311.16502v3.pdf:p0007:c0002",
          "2311.16502v3.pdf:p0058:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0007:c0001",
          "2311.16502v3.pdf:p0007:c0002",
          "2311.16502v3.pdf:p0058:c0001"
        ],
        "accepted_pages": [
          8,
          59
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0872-51317b4e4d",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0114:c0000",
          "2311.16502v3.pdf:p0078:c0001",
          "2311.16502v3.pdf:p0057:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0114:c0000",
          "2311.16502v3.pdf:p0078:c0001",
          "2311.16502v3.pdf:p0057:c0001"
        ],
        "accepted_pages": [
          58,
          79,
          115
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 436
      },
      {
        "sample_id": "mmlb-0873-d02fd8f6ca",
        "selected_top3_chunk_ids": [
          "2311.16502v3.pdf:p0013:c0001",
          "2311.16502v3.pdf:p0019:c0005",
          "2311.16502v3.pdf:p0078:c0001"
        ],
        "accepted_chunk_ids": [
          "2311.16502v3.pdf:p0013:c0001",
          "2311.16502v3.pdf:p0019:c0005",
          "2311.16502v3.pdf:p0078:c0001"
        ],
        "accepted_pages": [
          14,
          20,
          79
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 828
      },
      {
        "sample_id": "mmlb-0874-e08044b154",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0001:c0002",
          "2307.09288v2.pdf:p0073:c0002",
          "2307.09288v2.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0001:c0002",
          "2307.09288v2.pdf:p0073:c0002",
          "2307.09288v2.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          74
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 702
      },
      {
        "sample_id": "mmlb-0876-cda9cc196d",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0034:c0002",
          "2307.09288v2.pdf:p0054:c0000",
          "2307.09288v2.pdf:p0068:c0002"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0034:c0002",
          "2307.09288v2.pdf:p0054:c0000",
          "2307.09288v2.pdf:p0068:c0002"
        ],
        "accepted_pages": [
          35,
          55,
          69
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 638
      },
      {
        "sample_id": "mmlb-0878-e1d730e24a",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0047:c0001",
          "2307.09288v2.pdf:p0054:c0000",
          "2307.09288v2.pdf:p0049:c0000"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0047:c0001",
          "2307.09288v2.pdf:p0054:c0000",
          "2307.09288v2.pdf:p0049:c0000"
        ],
        "accepted_pages": [
          48,
          50,
          55
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0879-9b610a6f2c",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0053:c0000",
          "2307.09288v2.pdf:p0046:c0000",
          "2307.09288v2.pdf:p0052:c0000"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0053:c0000",
          "2307.09288v2.pdf:p0046:c0000",
          "2307.09288v2.pdf:p0052:c0000"
        ],
        "accepted_pages": [
          47,
          53,
          54
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0880-c09499b320",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0075:c0001",
          "2307.09288v2.pdf:p0075:c0000",
          "2307.09288v2.pdf:p0001:c0003"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0075:c0001",
          "2307.09288v2.pdf:p0075:c0000"
        ],
        "accepted_pages": [
          76
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0881-b69e0a07bf",
        "selected_top3_chunk_ids": [
          "2307.09288v2.pdf:p0064:c0000",
          "2307.09288v2.pdf:p0057:c0001",
          "2307.09288v2.pdf:p0063:c0000"
        ],
        "accepted_chunk_ids": [
          "2307.09288v2.pdf:p0064:c0000",
          "2307.09288v2.pdf:p0057:c0001",
          "2307.09288v2.pdf:p0063:c0000"
        ],
        "accepted_pages": [
          58,
          64,
          65
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0882-cbb1fb7658",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0031:c0002",
          "2312.09390v1.pdf:p0044:c0000",
          "2312.09390v1.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0031:c0002",
          "2312.09390v1.pdf:p0044:c0000",
          "2312.09390v1.pdf:p0011:c0001"
        ],
        "accepted_pages": [
          12,
          32,
          45
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 931
      },
      {
        "sample_id": "mmlb-0884-2cb7610240",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0041:c0000",
          "2312.09390v1.pdf:p0030:c0001",
          "2312.09390v1.pdf:p0042:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0041:c0000",
          "2312.09390v1.pdf:p0030:c0001"
        ],
        "accepted_pages": [
          31,
          42
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0886-eb09317d60",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0030:c0001",
          "2312.09390v1.pdf:p0031:c0002",
          "2312.09390v1.pdf:p0042:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0030:c0001",
          "2312.09390v1.pdf:p0031:c0002",
          "2312.09390v1.pdf:p0042:c0000"
        ],
        "accepted_pages": [
          31,
          32,
          43
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0887-3dcb35feb2",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0027:c0000",
          "2312.09390v1.pdf:p0034:c0000",
          "2312.09390v1.pdf:p0033:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0027:c0000",
          "2312.09390v1.pdf:p0034:c0000",
          "2312.09390v1.pdf:p0033:c0001"
        ],
        "accepted_pages": [
          28,
          34,
          35
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0888-9a14f62bb7",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0025:c0000",
          "2312.09390v1.pdf:p0022:c0002",
          "2312.09390v1.pdf:p0024:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0025:c0000",
          "2312.09390v1.pdf:p0022:c0002",
          "2312.09390v1.pdf:p0024:c0001"
        ],
        "accepted_pages": [
          23,
          25,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0889-269658d320",
        "selected_top3_chunk_ids": [
          "2312.09390v1.pdf:p0033:c0001",
          "2312.09390v1.pdf:p0045:c0001",
          "2312.09390v1.pdf:p0043:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.09390v1.pdf:p0033:c0001",
          "2312.09390v1.pdf:p0045:c0001",
          "2312.09390v1.pdf:p0043:c0001"
        ],
        "accepted_pages": [
          34,
          44,
          46
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 996
      },
      {
        "sample_id": "mmlb-0890-025345ec13",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0008:c0000",
          "mi_phone.pdf:p0013:c0000",
          "mi_phone.pdf:p0032:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0008:c0000",
          "mi_phone.pdf:p0013:c0000",
          "mi_phone.pdf:p0032:c0000"
        ],
        "accepted_pages": [
          9,
          14,
          33
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 429
      },
      {
        "sample_id": "mmlb-0892-0db04749fb",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0003:c0000",
          "mi_phone.pdf:p0001:c0000",
          "mi_phone.pdf:p0031:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0003:c0000",
          "mi_phone.pdf:p0001:c0000",
          "mi_phone.pdf:p0031:c0000"
        ],
        "accepted_pages": [
          2,
          4,
          32
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 406
      },
      {
        "sample_id": "mmlb-0893-f8fe6bf40d",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0009:c0000",
          "mi_phone.pdf:p0010:c0000",
          "mi_phone.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0009:c0000",
          "mi_phone.pdf:p0010:c0000",
          "mi_phone.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 528
      },
      {
        "sample_id": "mmlb-0894-772b0462c8",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0009:c0000",
          "mi_phone.pdf:p0010:c0000",
          "mi_phone.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0009:c0000",
          "mi_phone.pdf:p0010:c0000",
          "mi_phone.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 528
      },
      {
        "sample_id": "mmlb-0896-61116c8b6e",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0014:c0000",
          "mi_phone.pdf:p0015:c0000",
          "mi_phone.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0014:c0000",
          "mi_phone.pdf:p0015:c0000",
          "mi_phone.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 489
      },
      {
        "sample_id": "mmlb-0897-413414bd41",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0021:c0000",
          "mi_phone.pdf:p0022:c0000",
          "mi_phone.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0021:c0000",
          "mi_phone.pdf:p0022:c0000",
          "mi_phone.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          22,
          23,
          26
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 933
      },
      {
        "sample_id": "mmlb-0898-b4dbadd5df",
        "selected_top3_chunk_ids": [
          "mi_phone.pdf:p0002:c0000",
          "mi_phone.pdf:p0031:c0000",
          "mi_phone.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "mi_phone.pdf:p0002:c0000",
          "mi_phone.pdf:p0031:c0000",
          "mi_phone.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          3,
          24,
          32
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 541
      },
      {
        "sample_id": "mmlb-0900-156fb58a65",
        "selected_top3_chunk_ids": [
          "stereo_headset.pdf:p0008:c0000",
          "stereo_headset.pdf:p0047:c0000",
          "stereo_headset.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "stereo_headset.pdf:p0008:c0000",
          "stereo_headset.pdf:p0047:c0000",
          "stereo_headset.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          9,
          10,
          48
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 340
      },
      {
        "sample_id": "mmlb-0901-2495ac7b2c",
        "selected_top3_chunk_ids": [
          "stereo_headset.pdf:p0010:c0000",
          "stereo_headset.pdf:p0015:c0000",
          "stereo_headset.pdf:p0051:c0000"
        ],
        "accepted_chunk_ids": [
          "stereo_headset.pdf:p0010:c0000",
          "stereo_headset.pdf:p0015:c0000",
          "stereo_headset.pdf:p0051:c0000"
        ],
        "accepted_pages": [
          11,
          16,
          52
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 586
      },
      {
        "sample_id": "mmlb-0902-6e6ff61bc2",
        "selected_top3_chunk_ids": [
          "stereo_headset.pdf:p0130:c0000",
          "stereo_headset.pdf:p0018:c0000",
          "stereo_headset.pdf:p0129:c0000"
        ],
        "accepted_chunk_ids": [
          "stereo_headset.pdf:p0130:c0000",
          "stereo_headset.pdf:p0018:c0000",
          "stereo_headset.pdf:p0129:c0000"
        ],
        "accepted_pages": [
          19,
          130,
          131
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 621
      },
      {
        "sample_id": "mmlb-0903-1444437209",
        "selected_top3_chunk_ids": [
          "stereo_headset.pdf:p0050:c0000",
          "stereo_headset.pdf:p0051:c0000",
          "stereo_headset.pdf:p0060:c0000"
        ],
        "accepted_chunk_ids": [
          "stereo_headset.pdf:p0050:c0000",
          "stereo_headset.pdf:p0051:c0000",
          "stereo_headset.pdf:p0060:c0000"
        ],
        "accepted_pages": [
          51,
          52,
          61
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 983
      },
      {
        "sample_id": "mmlb-0905-487fd892e4",
        "selected_top3_chunk_ids": [
          "stereo_headset.pdf:p0049:c0000",
          "stereo_headset.pdf:p0019:c0001",
          "stereo_headset.pdf:p0069:c0000"
        ],
        "accepted_chunk_ids": [
          "stereo_headset.pdf:p0049:c0000",
          "stereo_headset.pdf:p0019:c0001",
          "stereo_headset.pdf:p0069:c0000"
        ],
        "accepted_pages": [
          20,
          50,
          70
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 222
      },
      {
        "sample_id": "mmlb-0907-af206e0f0e",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0026:c0000",
          "NYU_graduate.pdf:p0004:c0000",
          "NYU_graduate.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0026:c0000",
          "NYU_graduate.pdf:p0004:c0000",
          "NYU_graduate.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          5,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 478
      },
      {
        "sample_id": "mmlb-0908-333b8a1aa2",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0029:c0000",
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0029:c0000",
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0021:c0000"
        ],
        "accepted_pages": [
          22,
          23,
          30
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 435
      },
      {
        "sample_id": "mmlb-0910-a606f0d842",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0014:c0001",
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0014:c0001",
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          15,
          19,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 753
      },
      {
        "sample_id": "mmlb-0912-23818b3e83",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0021:c0000",
          "NYU_graduate.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0022:c0000",
          "NYU_graduate.pdf:p0021:c0000",
          "NYU_graduate.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          16,
          22,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 568
      },
      {
        "sample_id": "mmlb-0913-4cf42b8822",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0020:c0000",
          "NYU_graduate.pdf:p0012:c0000",
          "NYU_graduate.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0020:c0000",
          "NYU_graduate.pdf:p0012:c0000",
          "NYU_graduate.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          13,
          16,
          21
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 793
      },
      {
        "sample_id": "mmlb-0914-e8da19174d",
        "selected_top3_chunk_ids": [
          "NYU_graduate.pdf:p0015:c0000",
          "NYU_graduate.pdf:p0019:c0000",
          "NYU_graduate.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "NYU_graduate.pdf:p0015:c0000",
          "NYU_graduate.pdf:p0019:c0000",
          "NYU_graduate.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          10,
          16,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 535
      },
      {
        "sample_id": "mmlb-0915-a4725cdd4a",
        "selected_top3_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0007:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0007:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 596
      },
      {
        "sample_id": "mmlb-0916-d02e2e139c",
        "selected_top3_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0006:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0006:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          7,
          15,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 539
      },
      {
        "sample_id": "mmlb-0918-bc6d046999",
        "selected_top3_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0013:c0000"
        ],
        "accepted_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0013:c0000"
        ],
        "accepted_pages": [
          14,
          15,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 572
      },
      {
        "sample_id": "mmlb-0919-4f5c8974c7",
        "selected_top3_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0016:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0015:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0016:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0015:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          12,
          16,
          17
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 546
      },
      {
        "sample_id": "mmlb-0921-ba8cce92a6",
        "selected_top3_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0016:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "PWC_opportunity_of_lifetime.pdf:p0017:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0016:c0000",
          "PWC_opportunity_of_lifetime.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          15,
          17,
          18
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 388
      },
      {
        "sample_id": "mmlb-0922-c537307aed",
        "selected_top3_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0005:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0005:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          6,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0924-656d8781b0",
        "selected_top3_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0005:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0005:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          6,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 875
      },
      {
        "sample_id": "mmlb-0925-d734c0993c",
        "selected_top3_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0010:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0012:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "PP_2021.04.22_voting-access_REPORT.pdf:p0010:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0012:c0000",
          "PP_2021.04.22_voting-access_REPORT.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          10,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0926-0daeb5d9d2",
        "selected_top3_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0010:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0006:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0011:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0010:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0006:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0011:c0000"
        ],
        "accepted_pages": [
          7,
          11,
          12
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 951
      },
      {
        "sample_id": "mmlb-0927-a532b82df6",
        "selected_top3_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0003:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0003:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          4,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 838
      },
      {
        "sample_id": "mmlb-0929-45c7953cf3",
        "selected_top3_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0004:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0012:c0001",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0004:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0012:c0001",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          5,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0930-764034c98e",
        "selected_top3_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0016:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0016:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          10,
          17,
          19
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0931-14df4a7cbb",
        "selected_top3_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0008:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0008:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0009:c0000",
          "PG_20.07.30_U.S.-Views-China_final.pdf:p0007:c0000"
        ],
        "accepted_pages": [
          8,
          9,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 992
      },
      {
        "sample_id": "mmlb-0932-7e87646966",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0012:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0012:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          2,
          13,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 47
      },
      {
        "sample_id": "mmlb-0933-c4bc504b5b",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0012:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0012:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          2,
          13,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 47
      },
      {
        "sample_id": "mmlb-0934-b10d5b0458",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0016:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0001:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0016:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          2,
          17,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 101
      },
      {
        "sample_id": "mmlb-0935-a1da8ab5af",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0011:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0011:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0004:c0000"
        ],
        "accepted_pages": [
          5,
          12,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 163
      },
      {
        "sample_id": "mmlb-0936-7c09686aa3",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0005:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0019:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          4,
          6,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 167
      },
      {
        "sample_id": "mmlb-0937-d28db605b5",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0002:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0002:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 116
      },
      {
        "sample_id": "mmlb-0938-80dfe4328a",
        "selected_top3_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0002:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0003:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0002:c0000",
          "c31e6580d0175ab3f9d99d1ff0bfa000.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 116
      },
      {
        "sample_id": "mmlb-0939-7d1622bbc0",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0001",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0010:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0001",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          13
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0941-c271338ed9",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0000:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0001",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0000"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0000:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0012:c0001"
        ],
        "accepted_pages": [
          1,
          13
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0943-fd8dccbabe",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0001",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0007:c0000"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0945-a4a08d07c9",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0004:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0002:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0004:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0002:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0946-817eefe06b",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0001",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0011:c0001"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0008:c0001"
        ],
        "accepted_pages": [
          9
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0947-eeebedd1ce",
        "selected_top3_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0005:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0006:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "f86d073b0d735ac873a65d906ba82758.pdf:p0005:c0000",
          "f86d073b0d735ac873a65d906ba82758.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          6,
          7
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0948-ba026462d3",
        "selected_top3_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0000:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0007:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0000:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0007:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          1,
          6,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 859
      },
      {
        "sample_id": "mmlb-0949-bb6d995500",
        "selected_top3_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0000:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0000:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          1,
          6,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 852
      },
      {
        "sample_id": "mmlb-0950-e84a06b38c",
        "selected_top3_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0007:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0005:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0007:c0000",
          "a4f3ced0696009fec3179f493e4f28c4.pdf:p0014:c0000"
        ],
        "accepted_pages": [
          6,
          8,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0951-46be53f8db",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0953-e3c42cfd79",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0955-51dea386cf",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0956-7290307437",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0957-59258dd2b8",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0958-fe9a215e0e",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0959-c17fd0ca50",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0960-d6c6c8a968",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0961-5ec335c56a",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0962-8506d73d5b",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0964-19ce752a64",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0965-1d9d866b5f",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0967-98b640f826",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0968-29b00416ae",
        "selected_top3_chunk_ids": [],
        "accepted_chunk_ids": [],
        "accepted_pages": [],
        "accepted_chunks": 0,
        "retained_qwen_content_tokens": 0
      },
      {
        "sample_id": "mmlb-0969-99693cba28",
        "selected_top3_chunk_ids": [
          "2310.09158v1.pdf:p0004:c0002",
          "2310.09158v1.pdf:p0002:c0002",
          "2310.09158v1.pdf:p0010:c0002"
        ],
        "accepted_chunk_ids": [
          "2310.09158v1.pdf:p0004:c0002",
          "2310.09158v1.pdf:p0002:c0002",
          "2310.09158v1.pdf:p0010:c0002"
        ],
        "accepted_pages": [
          3,
          5,
          11
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0970-02af75ff3c",
        "selected_top3_chunk_ids": [
          "2310.09158v1.pdf:p0010:c0000",
          "2310.09158v1.pdf:p0004:c0000",
          "2310.09158v1.pdf:p0019:c0001"
        ],
        "accepted_chunk_ids": [
          "2310.09158v1.pdf:p0010:c0000",
          "2310.09158v1.pdf:p0004:c0000",
          "2310.09158v1.pdf:p0019:c0001"
        ],
        "accepted_pages": [
          5,
          11,
          20
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 977
      },
      {
        "sample_id": "mmlb-0973-98791094ed",
        "selected_top3_chunk_ids": [
          "2310.09158v1.pdf:p0007:c0000",
          "2310.09158v1.pdf:p0006:c0002",
          "2310.09158v1.pdf:p0005:c0000"
        ],
        "accepted_chunk_ids": [
          "2310.09158v1.pdf:p0007:c0000",
          "2310.09158v1.pdf:p0006:c0002",
          "2310.09158v1.pdf:p0005:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          8
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0974-c7ae94911b",
        "selected_top3_chunk_ids": [
          "2312.04350v3.pdf:p0006:c0002",
          "2312.04350v3.pdf:p0002:c0001",
          "2312.04350v3.pdf:p0000:c0000"
        ],
        "accepted_chunk_ids": [
          "2312.04350v3.pdf:p0006:c0002",
          "2312.04350v3.pdf:p0002:c0001",
          "2312.04350v3.pdf:p0000:c0000"
        ],
        "accepted_pages": [
          1,
          3,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0976-52019dbcd7",
        "selected_top3_chunk_ids": [
          "2312.04350v3.pdf:p0001:c0001",
          "2312.04350v3.pdf:p0026:c0001",
          "2312.04350v3.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "2312.04350v3.pdf:p0001:c0001",
          "2312.04350v3.pdf:p0026:c0001",
          "2312.04350v3.pdf:p0004:c0002"
        ],
        "accepted_pages": [
          2,
          5,
          27
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 914
      },
      {
        "sample_id": "mmlb-0977-998c333914",
        "selected_top3_chunk_ids": [
          "2312.04350v3.pdf:p0022:c0001",
          "2312.04350v3.pdf:p0002:c0002",
          "2312.04350v3.pdf:p0002:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.04350v3.pdf:p0022:c0001",
          "2312.04350v3.pdf:p0002:c0002",
          "2312.04350v3.pdf:p0002:c0001"
        ],
        "accepted_pages": [
          3,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0979-a30e045ea2",
        "selected_top3_chunk_ids": [
          "2312.04350v3.pdf:p0019:c0001",
          "2312.04350v3.pdf:p0022:c0000",
          "2312.04350v3.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "2312.04350v3.pdf:p0019:c0001",
          "2312.04350v3.pdf:p0022:c0000",
          "2312.04350v3.pdf:p0004:c0002"
        ],
        "accepted_pages": [
          5,
          20,
          23
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0980-1262322878",
        "selected_top3_chunk_ids": [
          "2312.04350v3.pdf:p0007:c0002",
          "2312.04350v3.pdf:p0024:c0000",
          "2312.04350v3.pdf:p0007:c0001"
        ],
        "accepted_chunk_ids": [
          "2312.04350v3.pdf:p0007:c0002",
          "2312.04350v3.pdf:p0024:c0000"
        ],
        "accepted_pages": [
          8,
          25
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0981-79285d61b7",
        "selected_top3_chunk_ids": [
          "2305.14160v4.pdf:p0002:c0001",
          "2305.14160v4.pdf:p0002:c0002",
          "2305.14160v4.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "2305.14160v4.pdf:p0002:c0001",
          "2305.14160v4.pdf:p0002:c0002",
          "2305.14160v4.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          3,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-0982-120913ce4b",
        "selected_top3_chunk_ids": [
          "2305.14160v4.pdf:p0003:c0001",
          "2305.14160v4.pdf:p0000:c0001",
          "2305.14160v4.pdf:p0003:c0000"
        ],
        "accepted_chunk_ids": [
          "2305.14160v4.pdf:p0003:c0001",
          "2305.14160v4.pdf:p0000:c0001",
          "2305.14160v4.pdf:p0003:c0000"
        ],
        "accepted_pages": [
          1,
          4
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0983-88e4b337fb",
        "selected_top3_chunk_ids": [
          "2305.14160v4.pdf:p0003:c0000",
          "2305.14160v4.pdf:p0013:c0001",
          "2305.14160v4.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "2305.14160v4.pdf:p0003:c0000",
          "2305.14160v4.pdf:p0013:c0001",
          "2305.14160v4.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          4,
          14
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0984-b8996e3346",
        "selected_top3_chunk_ids": [
          "2305.14160v4.pdf:p0005:c0000",
          "2305.14160v4.pdf:p0005:c0001",
          "2305.14160v4.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "2305.14160v4.pdf:p0005:c0000",
          "2305.14160v4.pdf:p0005:c0001",
          "2305.14160v4.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          6,
          7
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0986-186f06c6a2",
        "selected_top3_chunk_ids": [
          "2305.14160v4.pdf:p0007:c0001",
          "2305.14160v4.pdf:p0014:c0000",
          "2305.14160v4.pdf:p0014:c0001"
        ],
        "accepted_chunk_ids": [
          "2305.14160v4.pdf:p0007:c0001",
          "2305.14160v4.pdf:p0014:c0000",
          "2305.14160v4.pdf:p0014:c0001"
        ],
        "accepted_pages": [
          8,
          15
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0987-06732f37fa",
        "selected_top3_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0027:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0018:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0006:c0000"
        ],
        "accepted_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0027:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0018:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0006:c0000"
        ],
        "accepted_pages": [
          7,
          19,
          28
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1013
      },
      {
        "sample_id": "mmlb-0988-a0b8d501ee",
        "selected_top3_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0012:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0008:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0012:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0008:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          9,
          11,
          13
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 993
      },
      {
        "sample_id": "mmlb-0989-f12a178a99",
        "selected_top3_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0018:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0024:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0018:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0024:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          19,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 893
      },
      {
        "sample_id": "mmlb-0990-9bc14b655f",
        "selected_top3_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0020:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0019:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0024:c0000"
        ],
        "accepted_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0020:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0019:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0024:c0000"
        ],
        "accepted_pages": [
          20,
          21,
          25
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0991-0afec9e878",
        "selected_top3_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0032:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0001:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "SAO-StudentSupport_Guidebook-Content.pdf:p0032:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0001:c0000",
          "SAO-StudentSupport_Guidebook-Content.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          2,
          30,
          33
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-0992-9ffbe55b1e",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0002:c0000",
          "Guide-for-international-students-web.pdf:p0004:c0000",
          "Guide-for-international-students-web.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0002:c0000",
          "Guide-for-international-students-web.pdf:p0004:c0000",
          "Guide-for-international-students-web.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          3,
          5,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 490
      },
      {
        "sample_id": "mmlb-0993-04889b18ae",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0074:c0000",
          "Guide-for-international-students-web.pdf:p0035:c0000",
          "Guide-for-international-students-web.pdf:p0010:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0074:c0000",
          "Guide-for-international-students-web.pdf:p0035:c0000",
          "Guide-for-international-students-web.pdf:p0010:c0000"
        ],
        "accepted_pages": [
          11,
          36,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 501
      },
      {
        "sample_id": "mmlb-0994-cfc93b8392",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0064:c0000",
          "Guide-for-international-students-web.pdf:p0063:c0000",
          "Guide-for-international-students-web.pdf:p0002:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0064:c0000",
          "Guide-for-international-students-web.pdf:p0063:c0000",
          "Guide-for-international-students-web.pdf:p0002:c0000"
        ],
        "accepted_pages": [
          3,
          64,
          65
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 607
      },
      {
        "sample_id": "mmlb-0995-58c538c655",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0059:c0000",
          "Guide-for-international-students-web.pdf:p0006:c0000",
          "Guide-for-international-students-web.pdf:p0031:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0059:c0000",
          "Guide-for-international-students-web.pdf:p0006:c0000",
          "Guide-for-international-students-web.pdf:p0031:c0000"
        ],
        "accepted_pages": [
          7,
          32,
          60
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 549
      },
      {
        "sample_id": "mmlb-0996-5cf68216b0",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0032:c0000",
          "Guide-for-international-students-web.pdf:p0031:c0000",
          "Guide-for-international-students-web.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0032:c0000",
          "Guide-for-international-students-web.pdf:p0031:c0000",
          "Guide-for-international-students-web.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          16,
          32,
          33
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 705
      },
      {
        "sample_id": "mmlb-0997-3702666ce0",
        "selected_top3_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0060:c0000",
          "Guide-for-international-students-web.pdf:p0036:c0000",
          "Guide-for-international-students-web.pdf:p0035:c0000"
        ],
        "accepted_chunk_ids": [
          "Guide-for-international-students-web.pdf:p0060:c0000",
          "Guide-for-international-students-web.pdf:p0036:c0000",
          "Guide-for-international-students-web.pdf:p0035:c0000"
        ],
        "accepted_pages": [
          36,
          37,
          61
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 412
      },
      {
        "sample_id": "mmlb-0998-970f7178bc",
        "selected_top3_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0002:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0003:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0009:c0000"
        ],
        "accepted_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0002:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0003:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0009:c0000"
        ],
        "accepted_pages": [
          3,
          4,
          10
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 942
      },
      {
        "sample_id": "mmlb-1000-a1d2bd1cbb",
        "selected_top3_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0006:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0005:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0006:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0005:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          6,
          7,
          9
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 572
      },
      {
        "sample_id": "mmlb-1001-6c7d353b78",
        "selected_top3_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0023:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0000:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0008:c0000"
        ],
        "accepted_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0023:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0000:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0008:c0000"
        ],
        "accepted_pages": [
          1,
          9,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 446
      },
      {
        "sample_id": "mmlb-1002-a9ec580de2",
        "selected_top3_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0021:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0002:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0023:c0000"
        ],
        "accepted_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0021:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0002:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0023:c0000"
        ],
        "accepted_pages": [
          3,
          22,
          24
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 919
      },
      {
        "sample_id": "mmlb-1003-665ae56ab4",
        "selected_top3_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0010:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0006:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0015:c0000"
        ],
        "accepted_chunk_ids": [
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0010:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0006:c0000",
          "NUS-Business-School-BBA-Brochure-2024.pdf:p0015:c0000"
        ],
        "accepted_pages": [
          7,
          11,
          16
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 795
      },
      {
        "sample_id": "mmlb-1004-0f38d5be75",
        "selected_top3_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0006:c0000",
          "2021-Apple-Catalog.pdf:p0047:c0000",
          "2021-Apple-Catalog.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0006:c0000",
          "2021-Apple-Catalog.pdf:p0047:c0000",
          "2021-Apple-Catalog.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          7,
          48
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 686
      },
      {
        "sample_id": "mmlb-1006-09365d8651",
        "selected_top3_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0021:c0000",
          "2021-Apple-Catalog.pdf:p0020:c0000",
          "2021-Apple-Catalog.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0021:c0000",
          "2021-Apple-Catalog.pdf:p0020:c0000",
          "2021-Apple-Catalog.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          19,
          21,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 406
      },
      {
        "sample_id": "mmlb-1007-ba9150b20d",
        "selected_top3_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0030:c0000",
          "2021-Apple-Catalog.pdf:p0028:c0000",
          "2021-Apple-Catalog.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "2021-Apple-Catalog.pdf:p0030:c0000",
          "2021-Apple-Catalog.pdf:p0028:c0000",
          "2021-Apple-Catalog.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          29,
          30,
          31
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 365
      },
      {
        "sample_id": "mmlb-1008-f7a8f57d78",
        "selected_top3_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000"
        ],
        "accepted_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000"
        ],
        "accepted_pages": [
          32,
          107,
          174
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1009-99bdd1bc32",
        "selected_top3_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0091:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0107:c0000"
        ],
        "accepted_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0091:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000"
        ],
        "accepted_pages": [
          92,
          107
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1010-20dc6cae27",
        "selected_top3_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0106:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          32,
          42,
          107
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1011-26b958d828",
        "selected_top3_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          32,
          42,
          174
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1012-e279ce526a",
        "selected_top3_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0091:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0031:c0001"
        ],
        "accepted_chunk_ids": [
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0173:c0000",
          "ACTIVISIONBLIZZARD_2019_10K.pdf:p0091:c0000"
        ],
        "accepted_pages": [
          92,
          174
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1013-ede22ea351",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0069:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0069:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          2,
          6,
          70
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 976
      },
      {
        "sample_id": "mmlb-1014-40efbe0f61",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          38,
          71
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1015-912a920d96",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0023:c0000",
          "COSTCO_2021_10K.pdf:p0074:c0000",
          "COSTCO_2021_10K.pdf:p0075:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0023:c0000",
          "COSTCO_2021_10K.pdf:p0074:c0000",
          "COSTCO_2021_10K.pdf:p0075:c0000"
        ],
        "accepted_pages": [
          24,
          75,
          76
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1016-87749764e9",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0050:c0001",
          "COSTCO_2021_10K.pdf:p0018:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0050:c0001",
          "COSTCO_2021_10K.pdf:p0018:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001"
        ],
        "accepted_pages": [
          6,
          19,
          51
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 805
      },
      {
        "sample_id": "mmlb-1017-f908f5008e",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0069:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0069:c0000"
        ],
        "accepted_pages": [
          38,
          70
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1018-fac830873b",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0027:c0001"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0027:c0001"
        ],
        "accepted_pages": [
          2,
          28,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1019-0c08899e8b",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          2,
          19,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1020-8d7e521dbe",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0050:c0001",
          "COSTCO_2021_10K.pdf:p0037:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0050:c0001",
          "COSTCO_2021_10K.pdf:p0037:c0000"
        ],
        "accepted_pages": [
          2,
          38,
          51
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1021-cbb7f001ce",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000"
        ],
        "accepted_pages": [
          2,
          38,
          71
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1022-689a98096d",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0074:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0074:c0000",
          "COSTCO_2021_10K.pdf:p0070:c0000"
        ],
        "accepted_pages": [
          38,
          71,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1023-7d97b8bfe5",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0018:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          2,
          19,
          38
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1024-87929aca68",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0037:c0000",
          "COSTCO_2021_10K.pdf:p0001:c0000",
          "COSTCO_2021_10K.pdf:p0053:c0000"
        ],
        "accepted_pages": [
          2,
          38,
          54
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1025-58d3eac9dd",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0054:c0000",
          "COSTCO_2021_10K.pdf:p0028:c0001",
          "COSTCO_2021_10K.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0054:c0000",
          "COSTCO_2021_10K.pdf:p0028:c0001",
          "COSTCO_2021_10K.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          20,
          29,
          55
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-1026-c0b28f00f2",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0028:c0001",
          "COSTCO_2021_10K.pdf:p0054:c0000",
          "COSTCO_2021_10K.pdf:p0019:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0028:c0001",
          "COSTCO_2021_10K.pdf:p0054:c0000",
          "COSTCO_2021_10K.pdf:p0019:c0000"
        ],
        "accepted_pages": [
          20,
          29,
          55
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-1027-e932887257",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0023:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001",
          "COSTCO_2021_10K.pdf:p0074:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0023:c0000",
          "COSTCO_2021_10K.pdf:p0005:c0001",
          "COSTCO_2021_10K.pdf:p0074:c0000"
        ],
        "accepted_pages": [
          6,
          24,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1028-fe625f91cb",
        "selected_top3_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0018:c0000",
          "COSTCO_2021_10K.pdf:p0002:c0001",
          "COSTCO_2021_10K.pdf:p0040:c0000"
        ],
        "accepted_chunk_ids": [
          "COSTCO_2021_10K.pdf:p0018:c0000",
          "COSTCO_2021_10K.pdf:p0002:c0001",
          "COSTCO_2021_10K.pdf:p0040:c0000"
        ],
        "accepted_pages": [
          3,
          19,
          41
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1029-ca2331ad77",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0018:c0000",
          "NETFLIX_2015_10K.pdf:p0067:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0018:c0000",
          "NETFLIX_2015_10K.pdf:p0067:c0000"
        ],
        "accepted_pages": [
          19,
          67,
          68
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-1030-171972a7ca",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0042:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000",
          "NETFLIX_2015_10K.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0042:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000",
          "NETFLIX_2015_10K.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          41,
          42,
          43
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1031-09889bb47e",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0003:c0001",
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0026:c0002"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0003:c0001",
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0026:c0002"
        ],
        "accepted_pages": [
          4,
          27,
          67
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 963
      },
      {
        "sample_id": "mmlb-1032-341e0bec9d",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0023:c0001",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0039:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0023:c0001",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          22,
          24,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1033-460a2da851",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0059:c0002",
          "NETFLIX_2015_10K.pdf:p0039:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0059:c0002",
          "NETFLIX_2015_10K.pdf:p0039:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000"
        ],
        "accepted_pages": [
          40,
          41,
          60
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 819
      },
      {
        "sample_id": "mmlb-1034-e8579a9e5d",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0059:c0002",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0046:c0001"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0059:c0002",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0046:c0001"
        ],
        "accepted_pages": [
          22,
          47,
          60
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 787
      },
      {
        "sample_id": "mmlb-1035-1a4dd8875b",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0039:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000",
          "NETFLIX_2015_10K.pdf:p0041:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0039:c0000",
          "NETFLIX_2015_10K.pdf:p0040:c0000",
          "NETFLIX_2015_10K.pdf:p0041:c0000"
        ],
        "accepted_pages": [
          40,
          41,
          42
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1036-c27a26ee50",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0014:c0000",
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0003:c0001"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0014:c0000",
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0003:c0001"
        ],
        "accepted_pages": [
          4,
          15,
          67
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1037-ac93d4e4b2",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0042:c0000",
          "NETFLIX_2015_10K.pdf:p0014:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0066:c0000",
          "NETFLIX_2015_10K.pdf:p0042:c0000"
        ],
        "accepted_pages": [
          43,
          67
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1038-0263f361ad",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0041:c0000",
          "NETFLIX_2015_10K.pdf:p0039:c0000",
          "NETFLIX_2015_10K.pdf:p0053:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0041:c0000",
          "NETFLIX_2015_10K.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          40,
          42
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1039-5ec1f7d33f",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0021:c0000",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0017:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0021:c0000",
          "NETFLIX_2015_10K.pdf:p0021:c0001",
          "NETFLIX_2015_10K.pdf:p0017:c0000"
        ],
        "accepted_pages": [
          18,
          22
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1040-b9c69900b6",
        "selected_top3_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0020:c0000",
          "NETFLIX_2015_10K.pdf:p0060:c0000",
          "NETFLIX_2015_10K.pdf:p0021:c0000"
        ],
        "accepted_chunk_ids": [
          "NETFLIX_2015_10K.pdf:p0020:c0000",
          "NETFLIX_2015_10K.pdf:p0060:c0000"
        ],
        "accepted_pages": [
          21,
          61
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1041-e9f4f22330",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0018:c0002"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0018:c0002"
        ],
        "accepted_pages": [
          5,
          19,
          31
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 952
      },
      {
        "sample_id": "mmlb-1042-b3e7fba486",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0087:c0001",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0090:c0000"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0087:c0001",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0090:c0000"
        ],
        "accepted_pages": [
          31,
          88,
          91
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1043-40401fbdc6",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0090:c0000",
          "NIKE_2021_10K.pdf:p0087:c0001"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0090:c0000",
          "NIKE_2021_10K.pdf:p0087:c0001"
        ],
        "accepted_pages": [
          31,
          88,
          91
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1044-6bb9298ec5",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0038:c0000",
          "NIKE_2021_10K.pdf:p0004:c0002"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0038:c0000",
          "NIKE_2021_10K.pdf:p0004:c0002"
        ],
        "accepted_pages": [
          5,
          35,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1004
      },
      {
        "sample_id": "mmlb-1045-196b0da873",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0038:c0000",
          "NIKE_2021_10K.pdf:p0029:c0002"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0038:c0000",
          "NIKE_2021_10K.pdf:p0029:c0002"
        ],
        "accepted_pages": [
          30,
          35,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1046-0094bfb80c",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0018:c0002"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000",
          "NIKE_2021_10K.pdf:p0018:c0002"
        ],
        "accepted_pages": [
          5,
          19,
          31
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 952
      },
      {
        "sample_id": "mmlb-1047-009dbba50a",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0038:c0000"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0034:c0001",
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0038:c0000"
        ],
        "accepted_pages": [
          5,
          35,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1004
      },
      {
        "sample_id": "mmlb-1048-1a89b456b4",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0018:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0004:c0002",
          "NIKE_2021_10K.pdf:p0018:c0002",
          "NIKE_2021_10K.pdf:p0030:c0000"
        ],
        "accepted_pages": [
          5,
          19,
          31
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 952
      },
      {
        "sample_id": "mmlb-1049-903f5a5d35",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0090:c0000",
          "NIKE_2021_10K.pdf:p0060:c0000",
          "NIKE_2021_10K.pdf:p0059:c0000"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0090:c0000",
          "NIKE_2021_10K.pdf:p0060:c0000"
        ],
        "accepted_pages": [
          61,
          91
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1050-f3958dd2b5",
        "selected_top3_chunk_ids": [
          "NIKE_2021_10K.pdf:p0002:c0001",
          "NIKE_2021_10K.pdf:p0088:c0002",
          "NIKE_2021_10K.pdf:p0064:c0000"
        ],
        "accepted_chunk_ids": [
          "NIKE_2021_10K.pdf:p0002:c0001",
          "NIKE_2021_10K.pdf:p0088:c0002",
          "NIKE_2021_10K.pdf:p0064:c0000"
        ],
        "accepted_pages": [
          3,
          65,
          89
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 973
      },
      {
        "sample_id": "mmlb-1051-47b0ca507f",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0036:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0036:c0000"
        ],
        "accepted_pages": [
          37,
          39,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1052-1bd02be661",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0036:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0036:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          37,
          39
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1053-487598ae15",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0001:c0000",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0001:c0000",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          2,
          39,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1054-f8ab098077",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0001:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0001:c0000",
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          2,
          39,
          40
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1055-54807d78a7",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0063:c0001",
          "AMAZON_2017_10K.pdf:p0028:c0001"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0038:c0000",
          "AMAZON_2017_10K.pdf:p0063:c0001",
          "AMAZON_2017_10K.pdf:p0028:c0001"
        ],
        "accepted_pages": [
          29,
          39,
          64
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1056-c5a71e8025",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0056:c0000",
          "AMAZON_2017_10K.pdf:p0033:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0056:c0000",
          "AMAZON_2017_10K.pdf:p0033:c0000"
        ],
        "accepted_pages": [
          34,
          48,
          57
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1057-825444b161",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0035:c0000",
          "AMAZON_2017_10K.pdf:p0047:c0002"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0035:c0000",
          "AMAZON_2017_10K.pdf:p0047:c0002"
        ],
        "accepted_pages": [
          36,
          40,
          48
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1058-4101aa3cd9",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0001:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0039:c0000",
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0001:c0000"
        ],
        "accepted_pages": [
          2,
          40,
          48
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1059-7b080710af",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0042:c0002",
          "AMAZON_2017_10K.pdf:p0063:c0000",
          "AMAZON_2017_10K.pdf:p0028:c0002"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0042:c0002",
          "AMAZON_2017_10K.pdf:p0063:c0000",
          "AMAZON_2017_10K.pdf:p0028:c0002"
        ],
        "accepted_pages": [
          29,
          43,
          64
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1060-b55e3dde54",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0037:c0000",
          "AMAZON_2017_10K.pdf:p0027:c0001",
          "AMAZON_2017_10K.pdf:p0026:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0037:c0000",
          "AMAZON_2017_10K.pdf:p0027:c0001"
        ],
        "accepted_pages": [
          28,
          38
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1061-843eb08489",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0042:c0001",
          "AMAZON_2017_10K.pdf:p0048:c0002",
          "AMAZON_2017_10K.pdf:p0042:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0042:c0001",
          "AMAZON_2017_10K.pdf:p0048:c0002",
          "AMAZON_2017_10K.pdf:p0042:c0000"
        ],
        "accepted_pages": [
          43,
          49
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1062-8d12d9f4d9",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0048:c0002",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0047:c0002",
          "AMAZON_2017_10K.pdf:p0048:c0002",
          "AMAZON_2017_10K.pdf:p0039:c0000"
        ],
        "accepted_pages": [
          40,
          48,
          49
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1063-794c18a241",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0051:c0000",
          "AMAZON_2017_10K.pdf:p0070:c0000",
          "AMAZON_2017_10K.pdf:p0070:c0001"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0051:c0000",
          "AMAZON_2017_10K.pdf:p0070:c0000"
        ],
        "accepted_pages": [
          52,
          71
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1064-3eb8c6760f",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0054:c0000",
          "AMAZON_2017_10K.pdf:p0052:c0001",
          "AMAZON_2017_10K.pdf:p0047:c0002"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0054:c0000",
          "AMAZON_2017_10K.pdf:p0052:c0001",
          "AMAZON_2017_10K.pdf:p0047:c0002"
        ],
        "accepted_pages": [
          48,
          53,
          55
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 833
      },
      {
        "sample_id": "mmlb-1065-b36d9b71d3",
        "selected_top3_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0057:c0000",
          "AMAZON_2017_10K.pdf:p0027:c0002",
          "AMAZON_2017_10K.pdf:p0058:c0000"
        ],
        "accepted_chunk_ids": [
          "AMAZON_2017_10K.pdf:p0057:c0000",
          "AMAZON_2017_10K.pdf:p0027:c0002",
          "AMAZON_2017_10K.pdf:p0058:c0000"
        ],
        "accepted_pages": [
          28,
          58,
          59
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1066-796a863da4",
        "selected_top3_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0038:c0000",
          "ADOBE_2015_10K.pdf:p0085:c0000",
          "ADOBE_2015_10K.pdf:p0039:c0001"
        ],
        "accepted_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0038:c0000",
          "ADOBE_2015_10K.pdf:p0085:c0000"
        ],
        "accepted_pages": [
          39,
          86
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1067-32584a3b1f",
        "selected_top3_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0076:c0000",
          "ADOBE_2015_10K.pdf:p0094:c0000"
        ],
        "accepted_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0076:c0000",
          "ADOBE_2015_10K.pdf:p0094:c0000"
        ],
        "accepted_pages": [
          33,
          77,
          95
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1068-fd7dd90eea",
        "selected_top3_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0077:c0000",
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0074:c0000"
        ],
        "accepted_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0077:c0000",
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0074:c0000"
        ],
        "accepted_pages": [
          33,
          75,
          78
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1069-c6ed3485a9",
        "selected_top3_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0080:c0000",
          "ADOBE_2015_10K.pdf:p0102:c0000"
        ],
        "accepted_chunk_ids": [
          "ADOBE_2015_10K.pdf:p0032:c0000",
          "ADOBE_2015_10K.pdf:p0080:c0000"
        ],
        "accepted_pages": [
          33,
          81
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1070-a131fe8085",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001",
          "BESTBUY_2023_10K.pdf:p0021:c0001"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001"
        ],
        "accepted_pages": [
          26,
          32
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1071-c75fb0a1ad",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0022:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0022:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          23,
          26
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1072-64416c47d9",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0065:c0004",
          "BESTBUY_2023_10K.pdf:p0061:c0001",
          "BESTBUY_2023_10K.pdf:p0031:c0002"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0065:c0004",
          "BESTBUY_2023_10K.pdf:p0061:c0001",
          "BESTBUY_2023_10K.pdf:p0031:c0002"
        ],
        "accepted_pages": [
          32,
          62,
          66
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 985
      },
      {
        "sample_id": "mmlb-1073-83149c21e6",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0065:c0004",
          "BESTBUY_2023_10K.pdf:p0031:c0002",
          "BESTBUY_2023_10K.pdf:p0060:c0001"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0065:c0004",
          "BESTBUY_2023_10K.pdf:p0031:c0002",
          "BESTBUY_2023_10K.pdf:p0060:c0001"
        ],
        "accepted_pages": [
          32,
          61,
          66
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1074-d703ce9752",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0032:c0002",
          "BESTBUY_2023_10K.pdf:p0060:c0002",
          "BESTBUY_2023_10K.pdf:p0030:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0032:c0002",
          "BESTBUY_2023_10K.pdf:p0060:c0002",
          "BESTBUY_2023_10K.pdf:p0030:c0000"
        ],
        "accepted_pages": [
          31,
          33,
          61
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 798
      },
      {
        "sample_id": "mmlb-1075-6aa21d41f0",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          30,
          74,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1076-a35364edbc",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0038:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0038:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          30,
          39
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1077-bee6115c0a",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0031:c0001",
          "BESTBUY_2023_10K.pdf:p0044:c0000",
          "BESTBUY_2023_10K.pdf:p0036:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0031:c0001",
          "BESTBUY_2023_10K.pdf:p0044:c0000",
          "BESTBUY_2023_10K.pdf:p0036:c0000"
        ],
        "accepted_pages": [
          32,
          37,
          45
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1078-478781802a",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001"
        ],
        "accepted_pages": [
          32,
          74,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1016
      },
      {
        "sample_id": "mmlb-1079-012229f15f",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001",
          "BESTBUY_2023_10K.pdf:p0074:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0031:c0001"
        ],
        "accepted_pages": [
          26,
          32
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1080-e7e1038399",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          26,
          74,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-1081-13ea05fd06",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0018:c0000",
          "BESTBUY_2023_10K.pdf:p0004:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0018:c0000"
        ],
        "accepted_pages": [
          19,
          26
        ],
        "accepted_chunks": 2,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1082-01eb075bcb",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0038:c0000",
          "BESTBUY_2023_10K.pdf:p0063:c0001",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0038:c0000",
          "BESTBUY_2023_10K.pdf:p0063:c0001",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          30,
          39,
          64
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1083-a3bca6b891",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0063:c0001",
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0063:c0001",
          "BESTBUY_2023_10K.pdf:p0025:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000"
        ],
        "accepted_pages": [
          26,
          64,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1084-0894a70fc8",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0056:c0000",
          "BESTBUY_2023_10K.pdf:p0055:c0002",
          "BESTBUY_2023_10K.pdf:p0055:c0001"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0056:c0000",
          "BESTBUY_2023_10K.pdf:p0055:c0002",
          "BESTBUY_2023_10K.pdf:p0055:c0001"
        ],
        "accepted_pages": [
          56,
          57
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1085-e0fa5ea73c",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0025:c0000"
        ],
        "accepted_pages": [
          26,
          74,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1023
      },
      {
        "sample_id": "mmlb-1086-22f6928079",
        "selected_top3_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_chunk_ids": [
          "BESTBUY_2023_10K.pdf:p0074:c0000",
          "BESTBUY_2023_10K.pdf:p0073:c0000",
          "BESTBUY_2023_10K.pdf:p0029:c0000"
        ],
        "accepted_pages": [
          30,
          74,
          75
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1087-caad1eea44",
        "selected_top3_chunk_ids": [
          "3M_2018_10K.pdf:p0082:c0001",
          "3M_2018_10K.pdf:p0059:c0000",
          "3M_2018_10K.pdf:p0043:c0000"
        ],
        "accepted_chunk_ids": [
          "3M_2018_10K.pdf:p0082:c0001",
          "3M_2018_10K.pdf:p0059:c0000",
          "3M_2018_10K.pdf:p0043:c0000"
        ],
        "accepted_pages": [
          44,
          60,
          83
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 1024
      },
      {
        "sample_id": "mmlb-1088-252d5fb69c",
        "selected_top3_chunk_ids": [
          "3M_2018_10K.pdf:p0082:c0001",
          "3M_2018_10K.pdf:p0124:c0001",
          "3M_2018_10K.pdf:p0031:c0000"
        ],
        "accepted_chunk_ids": [
          "3M_2018_10K.pdf:p0082:c0001",
          "3M_2018_10K.pdf:p0124:c0001",
          "3M_2018_10K.pdf:p0031:c0000"
        ],
        "accepted_pages": [
          32,
          83,
          125
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 887
      },
      {
        "sample_id": "mmlb-1089-a907a2b286",
        "selected_top3_chunk_ids": [
          "3M_2018_10K.pdf:p0107:c0001",
          "3M_2018_10K.pdf:p0103:c0000",
          "3M_2018_10K.pdf:p0086:c0001"
        ],
        "accepted_chunk_ids": [
          "3M_2018_10K.pdf:p0107:c0001",
          "3M_2018_10K.pdf:p0103:c0000",
          "3M_2018_10K.pdf:p0086:c0001"
        ],
        "accepted_pages": [
          87,
          104,
          108
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 897
      },
      {
        "sample_id": "mmlb-1090-9f01448fd7",
        "selected_top3_chunk_ids": [
          "3M_2018_10K.pdf:p0072:c0001",
          "3M_2018_10K.pdf:p0032:c0001",
          "3M_2018_10K.pdf:p0063:c0002"
        ],
        "accepted_chunk_ids": [
          "3M_2018_10K.pdf:p0072:c0001",
          "3M_2018_10K.pdf:p0032:c0001",
          "3M_2018_10K.pdf:p0063:c0002"
        ],
        "accepted_pages": [
          33,
          64,
          73
        ],
        "accepted_chunks": 3,
        "retained_qwen_content_tokens": 731
      }
    ]
  },
  "complementarity": {
    "schema_version": 1,
    "status": "COMPLETE",
    "current_final_A3": {
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 98,
      "ComplementaryHit_count": 92,
      "ComplementaryHitRate": 0.10978520286396182,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 92,
      "ConditionalComplementaryHitRate": 0.25770308123249297
    },
    "MultiVector_raw_top3": {
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 111,
      "ComplementaryHit_count": 100,
      "ComplementaryHitRate": 0.11933174224343675,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 100,
      "ConditionalComplementaryHitRate": 0.2801120448179272
    },
    "MultiVector_final_packed": {
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 107,
      "ComplementaryHit_count": 96,
      "ComplementaryHitRate": 0.11455847255369929,
      "conditional_population_n": 357,
      "ConditionalComplementaryHit_count": 96,
      "ConditionalComplementaryHitRate": 0.2689075630252101
    },
    "packed_delta_vs_current_final": {
      "NEW_GOLD_PAGE_BEYOND_C3_COUNT": 9,
      "ComplementaryHit_count": 4,
      "ComplementaryHitRate": 0.004773269689737472,
      "ConditionalComplementaryHitRate": 0.011204481792717103
    },
    "frozen_Visual_C3": {
      "n": 838,
      "EvidenceHit": 0.7696897374701671,
      "EvidenceRecall": 0.6610064954933691,
      "AllEvidenceRecall": 0.5739856801909308
    },
    "C3_union_MultiVector_raw_top3": {
      "n": 838,
      "EvidenceHit": 0.8233890214797136,
      "EvidenceRecall": 0.7261908404509835,
      "AllEvidenceRecall": 0.6384248210023866
    },
    "raw_union_delta_vs_C3": {
      "EvidenceHit": 0.05369928400954649,
      "EvidenceRecall": 0.06518434495761438,
      "AllEvidenceRecall": 0.06443914081145585
    },
    "raw_union_delta_vs_current_final_union": {
      "EvidenceHit": 0.0011933174224343368,
      "EvidenceRecall": 0.005066390120089137,
      "AllEvidenceRecall": 0.004773269689737458
    }
  },
  "descriptive_targets": {
    "Text_Hit_ge_55": false,
    "Text_Hit_ge_60": false,
    "Union_Hit_ge_85": false,
    "Union_Recall_ge_76": false,
    "Union_AllRecall_ge_68": false
  },
  "engineering": {
    "schema_version": 1,
    "status": "COMPLETE",
    "model_load_ms": 1554.901899999095,
    "initial_parameter_devices_before_first_encode": [
      "cpu"
    ],
    "one_time_unique_passage_multivector_encoding_seconds": 185.0738572998047,
    "passage_cache_construction_excluded_from_per_query_latency": true,
    "query_multivector_encoding_ms": {
      "n": 838,
      "mean": 28.380197165404983,
      "median": 26.500732421875,
      "P95_nearest_rank": 36.499267578125,
      "max": 126.000244140625
    },
    "top20_scoring_and_sorting_ms": {
      "n": 838,
      "mean": 3.114137350778975,
      "median": 3.7442499997268897,
      "P95_nearest_rank": 4.924400000163587,
      "max": 31.08999999858497
    },
    "total_query_side_reranking_ms_after_passage_cache_exists": {
      "n": 838,
      "mean": 31.494334516183958,
      "median": 29.99871308640286,
      "P95_nearest_rank": 40.087233203521464,
      "max": 129.63674414207344
    },
    "GPU": "NVIDIA GeForce RTX 3060",
    "CUDA_peak_allocated_mb": 1085.03662109375,
    "CUDA_peak_reserved_mb": 1090.0,
    "OOM": 0,
    "CPU_offload": false,
    "parameter_devices_after_encoding": [
      "cuda:0"
    ],
    "deployment_PASS_claimed": false
  },
  "storage": {
    "schema_version": 1,
    "status": "COMPLETE",
    "observed_dimension": 1024,
    "observed_dtype": "float32",
    "observed_bytes_per_scalar": 4,
    "unique_candidate_passages": 4379,
    "observed_passage_token_vectors": 1558158,
    "observed_token_vectors_per_passage": {
      "mean": 355.82507421785795,
      "median": 409,
      "min": 2,
      "max": 511
    },
    "cached_unique_candidate_passage_raw_tensor_bytes": 6382215168,
    "cached_unique_candidate_passage_npy_bytes": 6382775680,
    "cached_query_npy_bytes": 80888576,
    "actual_P1C_representation_cache_bytes": 6463664256,
    "PROJECTED_FULL_CORPUS_MULTIVECTOR_STORAGE": {
      "label": "ESTIMATE_NOT_EXACT_FULL_CORPUS_STORAGE",
      "full_corpus_chunks": 8214,
      "projected_raw_tensor_bytes": 11971572365.825987,
      "projected_npy_file_bytes": 11972623757.825987,
      "basis": "observed mean bytes across 4379 unique frozen top20 candidate passages"
    }
  },
  "calls": {
    "schema_version": 1,
    "status": "COMPLETE",
    "OpenAI_calls": 0,
    "GPT_evaluator_calls": 0,
    "Qwen_reader_calls": 0,
    "ColPali_reruns": 0,
    "dense_document_embedding_rebuilds": 0,
    "sparse_BGE_calls": 0,
    "multi_vector_query_encodes": 838,
    "multi_vector_passage_encodes": 4379,
    "duplicate_passage_encodes_avoided": 8416,
    "multi_vector_scoring_pairs": 12795,
    "failed_encodes": 0,
    "retry_count": 0,
    "execution_attempts": 3,
    "post_encode_validation_failures": 2,
    "representation_reencodes": 0,
    "external_payloads": 0
  },
  "success_gate": {
    "A_final_text_hit_delta_ge_3pp": false,
    "B_final_union_hit_delta_ge_2pp": false,
    "C_final_union_all_recall_delta_ge_2pp": false,
    "D_final_complementary_hit_delta_ge_2pp": false,
    "E_F2_rescues_gt_evidence_regressions": true,
    "F_no_unsupported_mutation": true
  },
  "decision": "TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN",
  "recommendation": "TEXT-A3-V2-P1A — BGE-M3 DENSE+SPARSE CANDIDATE RETRIEVAL STUDY",
  "result_lock_sha256": "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"
}
```

Recommended next milestone (not launched): `TEXT-A3-V2-P1A — BGE-M3 DENSE+SPARSE CANDIDATE RETRIEVAL STUDY`

STOP.
