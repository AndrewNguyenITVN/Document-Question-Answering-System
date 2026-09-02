# HYBRID-V2-TEXT-P1E0 Native/Layout Headroom Audit

Decision: `TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_LIMITED`

- MMLONGBENCH_BENCHMARK_TUNED
- POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION
- EVIDENCE_LABEL_GUIDED_EXTRACTION_AUDIT
- NOT_INDEPENDENT_CONFIRMATION
- NO_EXTERNAL_GENERALIZATION_CLAIM
- OBJECTIVE_PROXY_ANALYSIS_ONLY
- NO_MANUAL_DOCUMENT_CLASSIFICATION
- NO_OCR
- NO_RETRIEVAL_TREATMENT

Audit only. No E1/E2 corpus, OCR, retrieval, model, answer-string, manual classification, or QA outcome was used.

```json
{
  "preregistration_commit": "6e2a81f6a6c2b177a49bf0b44fc3f396d0c133c6",
  "F0_identity": {
    "n": 206,
    "sample_list_sha256": "5a5c2e444174df5096f7469eb1a270630cd57e5cfc6988cf37fb88ca76b33927"
  },
  "gold_pages": {
    "sample_page_instances": 452,
    "valid_sample_page_instances": 441,
    "invalid_sample_page_instances": 11,
    "F0_samples_with_invalid_page_label": 8,
    "unique_document_pages": 380,
    "valid_unique_document_pages": 369,
    "invalid_unique_labeled_pages": 11,
    "rows_sha256": "ef07923ec47fc2eab0a0c1f8f9e2851512ad0a3f6171e64c93e23c8981b6971b",
    "unique_rows_sha256": "8bc7bea28555738e7f7972445690792c8e20ad53b3b70302c3bf8eba1dcf0daa"
  },
  "reference632": {
    "n": 632,
    "sample_list_sha256": "a40abe200d62a189d0be508e08ed91907bff6ae4a61db3f15e864bfcfc25e309",
    "role": "descriptive_control_only"
  },
  "root_paths": {
    "schema_version": 1,
    "status": "COMPLETE",
    "mutually_exclusive": true,
    "sums_to_206": true,
    "categories": {
      "R0_NO_NATIVE_TEXT_OBJECTS": {
        "n": 198,
        "rate": 0.9611650485436893
      },
      "R1_NATIVE_OBJECTS_BUT_CURRENT_PLAIN_EMPTY": {
        "n": 0,
        "rate": 0.0
      },
      "R2_CURRENT_PLAIN_TEXT_PRESENT_BUT_NO_USABLE_CHUNK": {
        "n": 0,
        "rate": 0.0
      },
      "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION": {
        "n": 8,
        "rate": 0.038834951456310676
      }
    }
  },
  "native_headroom": {
    "schema_version": 1,
    "status": "COMPLETE",
    "F0_n": 206,
    "F0_RECOVERABLE_NATIVE_SAMPLE_COUNT": 0,
    "F0_RECOVERABLE_NATIVE_SAMPLE_RATE": 0.0,
    "F0_labeled_gold_page_instance_count": 452,
    "F0_valid_gold_page_instance_count": 441,
    "F0_invalid_gold_page_instance_count": 11,
    "F0_native_page_instance_count": 0,
    "F0_native_page_instance_rate_over_all_labeled_instances": 0.0,
    "F0_native_page_instance_rate_over_valid_instances": 0.0,
    "F0_labeled_unique_document_page_count": 380,
    "F0_valid_unique_document_page_count": 369,
    "F0_invalid_unique_labeled_page_count": 11,
    "F0_native_unique_document_page_count": 0,
    "F0_native_unique_document_page_rate_over_all_labeled_unique": 0.0,
    "F0_native_unique_document_page_rate_over_valid_unique": 0.0,
    "NATIVE_OBJECT_SAMPLE_COVERAGE_PROXY": 0.7541766109785203,
    "NATIVE_OBJECT_PAGE_INSTANCE_COVERAGE_PROXY": 0.7118429385687144,
    "not_retrieval_score": true,
    "not_deployable_corpus_score": true
  },
  "availability": {
    "SORTED_TEXT_AVAILABILITY_PROXY": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0,
      "F0_sample_positive_n": 0
    },
    "BLOCK_TEXT_PRESENT_CURRENT_PLAIN_EMPTY": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0,
      "F0_sample_positive_n": 0
    },
    "SPAN_TEXT_PRESENT_CURRENT_PLAIN_EMPTY": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0,
      "F0_sample_positive_n": 0
    },
    "RAW_CHAR_PRESENT_CURRENT_PLAIN_EMPTY": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0,
      "F0_sample_positive_n": 0
    }
  },
  "layout": {
    "schema_version": 1,
    "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY",
    "definition": {
      "left_center_lt": 0.45,
      "right_center_gt": 0.55,
      "minimum_nontrivial_blocks_each_side": 2,
      "nontrivial_block_chars_min": 10,
      "combined_left_right_chars_min": 100
    },
    "F0": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0
    },
    "F0_sample_positive_n": 0,
    "reference632": {
      "sample_page_instance_n": 1126,
      "sample_page_instance_positive_n": 573,
      "sample_page_instance_rate": 0.5088809946714032,
      "unique_page_n": 858,
      "unique_page_positive_n": 446,
      "unique_page_rate": 0.5198135198135199
    }
  },
  "images_drawings": {
    "schema_version": 1,
    "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY",
    "image_dominance_definition": {
      "image_rectangle_union_area_fraction_min": 0.7,
      "native_word_count_lt": 20
    },
    "drawing_definition": {
      "drawing_count_min": 20,
      "decision_control": false
    },
    "image_F0": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 423,
      "sample_page_instance_rate": 0.9591836734693877,
      "unique_page_n": 369,
      "unique_page_positive_n": 355,
      "unique_page_rate": 0.962059620596206
    },
    "image_F0_sample_positive_n": 188,
    "drawing_F0": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 13,
      "sample_page_instance_rate": 0.02947845804988662,
      "unique_page_n": 369,
      "unique_page_positive_n": 10,
      "unique_page_rate": 0.02710027100271003
    },
    "drawing_F0_sample_positive_n": 7,
    "image_reference632": {
      "sample_page_instance_n": 1126,
      "sample_page_instance_positive_n": 32,
      "sample_page_instance_rate": 0.028419182948490232,
      "unique_page_n": 858,
      "unique_page_positive_n": 26,
      "unique_page_rate": 0.030303030303030304
    },
    "drawing_reference632": {
      "sample_page_instance_n": 1126,
      "sample_page_instance_positive_n": 517,
      "sample_page_instance_rate": 0.4591474245115453,
      "unique_page_n": 858,
      "unique_page_positive_n": 366,
      "unique_page_rate": 0.42657342657342656
    },
    "unsupported_scan_claim": false,
    "unsupported_chart_claim": false
  },
  "tables": {
    "schema_version": 1,
    "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY",
    "API": "AVAILABLE",
    "F0": {
      "sample_page_instance_n": 441,
      "sample_page_instance_positive_n": 0,
      "sample_page_instance_rate": 0.0,
      "unique_page_n": 369,
      "unique_page_positive_n": 0,
      "unique_page_rate": 0.0
    },
    "F0_sample_positive_n": 0,
    "reference632": {
      "sample_page_instance_n": 1126,
      "sample_page_instance_positive_n": 476,
      "sample_page_instance_rate": 0.4227353463587922,
      "unique_page_n": 858,
      "unique_page_positive_n": 331,
      "unique_page_rate": 0.38578088578088576
    },
    "table_contents_used": false
  },
  "curves": {
    "schema_version": 1,
    "status": "COMPLETE",
    "F0_labeled_sample_page_instances": 452,
    "F0_invalid_sample_page_instances_not_probed": 11,
    "F0_valid_sample_page_instances": {
      "n": 441,
      "native_nonwhitespace_characters": [
        {
          "threshold_gte": 1,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 10,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 25,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 50,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 100,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 250,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 500,
          "n": 0,
          "rate": 0.0
        }
      ],
      "native_word_count": [
        {
          "threshold_gte": 1,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 5,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 10,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 20,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 50,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 100,
          "n": 0,
          "rate": 0.0
        }
      ]
    },
    "F0_valid_unique_pages": {
      "n": 369,
      "native_nonwhitespace_characters": [
        {
          "threshold_gte": 1,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 10,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 25,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 50,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 100,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 250,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 500,
          "n": 0,
          "rate": 0.0
        }
      ],
      "native_word_count": [
        {
          "threshold_gte": 1,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 5,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 10,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 20,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 50,
          "n": 0,
          "rate": 0.0
        },
        {
          "threshold_gte": 100,
          "n": 0,
          "rate": 0.0
        }
      ]
    },
    "reference632_labeled_sample_page_instances": 1127,
    "reference632_invalid_sample_page_instances_not_probed": 1,
    "reference632_valid_sample_page_instances": {
      "n": 1126,
      "native_nonwhitespace_characters": [
        {
          "threshold_gte": 1,
          "n": 1124,
          "rate": 0.9982238010657194
        },
        {
          "threshold_gte": 10,
          "n": 1121,
          "rate": 0.9955595026642984
        },
        {
          "threshold_gte": 25,
          "n": 1118,
          "rate": 0.9928952042628775
        },
        {
          "threshold_gte": 50,
          "n": 1109,
          "rate": 0.9849023090586145
        },
        {
          "threshold_gte": 100,
          "n": 1088,
          "rate": 0.9662522202486679
        },
        {
          "threshold_gte": 250,
          "n": 1046,
          "rate": 0.9289520426287744
        },
        {
          "threshold_gte": 500,
          "n": 992,
          "rate": 0.8809946714031972
        }
      ],
      "native_word_count": [
        {
          "threshold_gte": 1,
          "n": 1124,
          "rate": 0.9982238010657194
        },
        {
          "threshold_gte": 5,
          "n": 1115,
          "rate": 0.9902309058614565
        },
        {
          "threshold_gte": 10,
          "n": 1106,
          "rate": 0.9822380106571936
        },
        {
          "threshold_gte": 20,
          "n": 1077,
          "rate": 0.9564831261101243
        },
        {
          "threshold_gte": 50,
          "n": 1043,
          "rate": 0.9262877442273535
        },
        {
          "threshold_gte": 100,
          "n": 997,
          "rate": 0.8854351687388987
        }
      ]
    }
  },
  "capture_ratio": {
    "schema_version": 1,
    "status": "COMPLETE",
    "denominator_nonzero_n": 1,
    "distribution": {
      "n": 1,
      "mean": 0.0,
      "median": 0.0,
      "P25_nearest_rank": 0.0,
      "P75_nearest_rank": 0.0,
      "P90_nearest_rank": 0.0,
      "P95_nearest_rank": 0.0,
      "max": 0.0
    },
    "bucket_counts": {
      "ratio_eq_0": 1,
      "ratio_gt_0_lt_0.25": 0,
      "ratio_gte_0.25_lt_0.50": 0,
      "ratio_gte_0.50_lt_0.75": 0,
      "ratio_gte_0.75": 0
    },
    "bucket_rates_over_nonzero_denominator": {
      "ratio_eq_0": 1.0,
      "ratio_gt_0_lt_0.25": 0.0,
      "ratio_gte_0.25_lt_0.50": 0.0,
      "ratio_gte_0.50_lt_0.75": 0.0,
      "ratio_gte_0.75": 0.0
    },
    "computation_capped": false
  },
  "reference_comparison": {
    "schema_version": 1,
    "status": "DESCRIPTIVE_CONTROL_COMPARISON_ONLY",
    "measurement_unit": "sample-page instance",
    "F0": {
      "sample_page_instances": 441,
      "descriptive": {
        "native_word_count": {
          "n": 441,
          "mean": 0.0,
          "median": 0.0,
          "P25_nearest_rank": 0.0,
          "P75_nearest_rank": 0.0,
          "P90_nearest_rank": 0.0,
          "P95_nearest_rank": 0.0,
          "max": 0.0
        },
        "native_object_chars": {
          "n": 441,
          "mean": 0.009070294784580499,
          "median": 0.0,
          "P25_nearest_rank": 0.0,
          "P75_nearest_rank": 0.0,
          "P90_nearest_rank": 0.0,
          "P95_nearest_rank": 0.0,
          "max": 4.0
        },
        "text_block_count": {
          "n": 441,
          "mean": 0.0,
          "median": 0.0,
          "P25_nearest_rank": 0.0,
          "P75_nearest_rank": 0.0,
          "P90_nearest_rank": 0.0,
          "P95_nearest_rank": 0.0,
          "max": 0.0
        },
        "span_count": {
          "n": 441,
          "mean": 0.009070294784580499,
          "median": 0.0,
          "P25_nearest_rank": 0.0,
          "P75_nearest_rank": 0.0,
          "P90_nearest_rank": 0.0,
          "P95_nearest_rank": 0.0,
          "max": 4.0
        }
      },
      "current_plain_capture_ratio": {
        "n": 1,
        "mean": 0.0,
        "median": 0.0,
        "P25_nearest_rank": 0.0,
        "P75_nearest_rank": 0.0,
        "P90_nearest_rank": 0.0,
        "P95_nearest_rank": 0.0,
        "max": 0.0
      },
      "image_dominant": {
        "sample_page_instance_n": 441,
        "sample_page_instance_positive_n": 423,
        "sample_page_instance_rate": 0.9591836734693877,
        "unique_page_n": 369,
        "unique_page_positive_n": 355,
        "unique_page_rate": 0.962059620596206
      },
      "multi_region": {
        "sample_page_instance_n": 441,
        "sample_page_instance_positive_n": 0,
        "sample_page_instance_rate": 0.0,
        "unique_page_n": 369,
        "unique_page_positive_n": 0,
        "unique_page_rate": 0.0
      },
      "table_detector": {
        "sample_page_instance_n": 441,
        "sample_page_instance_positive_n": 0,
        "sample_page_instance_rate": 0.0,
        "unique_page_n": 369,
        "unique_page_positive_n": 0,
        "unique_page_rate": 0.0
      }
    },
    "reference632": {
      "sample_page_instances": 1126,
      "descriptive": {
        "native_word_count": {
          "n": 1126,
          "mean": 362.8827708703375,
          "median": 330.0,
          "P25_nearest_rank": 196.0,
          "P75_nearest_rank": 521.0,
          "P90_nearest_rank": 678.0,
          "P95_nearest_rank": 759.0,
          "max": 1903.0
        },
        "native_object_chars": {
          "n": 1126,
          "mean": 2225.791296625222,
          "median": 1986.0,
          "P25_nearest_rank": 1156.0,
          "P75_nearest_rank": 3216.0,
          "P90_nearest_rank": 4338.0,
          "P95_nearest_rank": 4801.0,
          "max": 8348.0
        },
        "text_block_count": {
          "n": 1126,
          "mean": 23.02220248667851,
          "median": 15.0,
          "P25_nearest_rank": 9.0,
          "P75_nearest_rank": 29.0,
          "P90_nearest_rank": 43.0,
          "P95_nearest_rank": 59.0,
          "max": 1551.0
        },
        "span_count": {
          "n": 1126,
          "mean": 103.57726465364121,
          "median": 83.0,
          "P25_nearest_rank": 42.0,
          "P75_nearest_rank": 134.0,
          "P90_nearest_rank": 212.0,
          "P95_nearest_rank": 271.0,
          "max": 2957.0
        }
      },
      "current_plain_capture_ratio": {
        "n": 1124,
        "mean": 1.0989826907584899,
        "median": 1.0116667701413464,
        "P25_nearest_rank": 0.9978021978021978,
        "P75_nearest_rank": 1.0296875,
        "P90_nearest_rank": 1.0630291627469426,
        "P95_nearest_rank": 1.1389645776566757,
        "max": 8.554621848739496
      },
      "image_dominant": {
        "sample_page_instance_n": 1126,
        "sample_page_instance_positive_n": 32,
        "sample_page_instance_rate": 0.028419182948490232,
        "unique_page_n": 858,
        "unique_page_positive_n": 26,
        "unique_page_rate": 0.030303030303030304
      },
      "multi_region": {
        "sample_page_instance_n": 1126,
        "sample_page_instance_positive_n": 573,
        "sample_page_instance_rate": 0.5088809946714032,
        "unique_page_n": 858,
        "unique_page_positive_n": 446,
        "unique_page_rate": 0.5198135198135199
      },
      "table_detector": {
        "sample_page_instance_n": 1126,
        "sample_page_instance_positive_n": 476,
        "sample_page_instance_rate": 0.4227353463587922,
        "unique_page_n": 858,
        "unique_page_positive_n": 331,
        "unique_page_rate": 0.38578088578088576
      }
    },
    "hypothesis_tests": false
  },
  "concentration": {
    "schema_version": 1,
    "status": "COMPLETE",
    "documents_with_F0": 39,
    "top_document_counts": [
      {
        "doc_id": "germanwingsdigitalcrisisanalysis-150403064828-conversion-gate01_95.pdf",
        "F0_samples": 11
      },
      {
        "doc_id": "indonesiamobilemarketresearch-ag-150106055934-conversion-gate02_95.pdf",
        "F0_samples": 9
      },
      {
        "doc_id": "bigdatatrends-120723191058-phpapp02_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "catvsdogdlpycon15se-150512122612-lva1-app6891_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "dr-vorapptchapter1emissionsources-121120210508-phpapp02_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "ecommerceopportunityindia-141124010546-conversion-gate01_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "measuringsuccessonfacebooktwitterlinkedin-160317142140_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "reportq32015-151009093138-lva1-app6891_95.pdf",
        "F0_samples": 8
      },
      {
        "doc_id": "amb-siteaudits-ds15-150204174043-conversion-gate01_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "chapter8-geneticscompatibilitymode-141214140247-conversion-gate02_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "ddoseattle-150627210357-lva1-app6891_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "earlybird-110722143746-phpapp02_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "efis-140411041451-phpapp01_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "finalmediafindingspdf-141228031149-conversion-gate02_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "nielsen2015musicbizpresentation-final-150526143534-lva1-app6891_95.pdf",
        "F0_samples": 7
      },
      {
        "doc_id": "asdaaburson-marstellerarabyouthsurvey2014-140407100615-phpapp01_95.pdf",
        "F0_samples": 6
      },
      {
        "doc_id": "bariumswallowpresentation-090810084400-phpapp01_95.pdf",
        "F0_samples": 6
      },
      {
        "doc_id": "digitalmeasurementframework22feb2011v6novideo-110221233835-phpapp01_95.pdf",
        "F0_samples": 6
      },
      {
        "doc_id": "earthlinkweb-150213112111-conversion-gate02_95.pdf",
        "F0_samples": 6
      },
      {
        "doc_id": "formwork-150318073913-conversion-gate01_95.pdf",
        "F0_samples": 6
      }
    ],
    "F0_samples_per_document": {
      "median": 6,
      "P75_nearest_rank": 7,
      "P90_nearest_rank": 8,
      "max": 11
    },
    "top5_fraction_of_206": 0.21359223300970873,
    "top10_fraction_of_206": 0.39805825242718446,
    "top20_fraction_of_206": 0.7135922330097088
  },
  "duplicates": {
    "schema_version": 1,
    "status": "COMPLETE",
    "F0_samples": 206,
    "sample_page_instances": 441,
    "unique_document_pages": 369,
    "duplicate_instance_excess": 72,
    "unique_pages_repeated_across_samples": 67,
    "F0_samples_with_at_least_one_repeated_gold_page": 89,
    "later_extraction_work_unique_pages": 369
  },
  "engineering": {
    "schema_version": 1,
    "status": "COMPLETE_WITH_DOCUMENTED_OPERATIONAL_RETRY",
    "total_labeled_sample_page_instances_requested": 1579,
    "valid_sample_page_instances": 1567,
    "invalid_out_of_range_sample_page_instances_not_probed": 12,
    "F0_labeled_sample_page_instances": 452,
    "F0_valid_sample_page_instances": 441,
    "reference632_labeled_sample_page_instances": 1127,
    "reference632_valid_sample_page_instances": 1126,
    "unique_valid_PDF_pages": 1225,
    "completed_probe_passes": 2,
    "total_PyMuPDF_page_probes_all_passes": 2450,
    "successful_pass_wall_clock_seconds": 232.58755350000138,
    "prior_pass_measured_page_probe_seconds": 231.17863639999996,
    "total_measured_page_probe_seconds_all_passes": 462.52244660001816,
    "per_unique_page_probe_ms_successful_pass": {
      "n": 1225,
      "mean": 188.85208995919854,
      "median": 85.55039999919245,
      "P25_nearest_rank": 14.99840000178665,
      "P75_nearest_rank": 164.36049999902025,
      "P90_nearest_rank": 293.63630000079866,
      "P95_nearest_rank": 433.15760000041337,
      "max": 57814.2912000003
    },
    "find_tables_ms_successful_pass": {
      "n": 1225,
      "mean": 89.40957412239204,
      "median": 36.42450000188546,
      "P25_nearest_rank": 0.20900000163237564,
      "P75_nearest_rank": 97.51659999892581,
      "P90_nearest_rank": 190.99650000134716,
      "P95_nearest_rank": 314.88589999935357,
      "max": 7730.5103999970015
    },
    "model_or_reader_latency_claim": false
  },
  "calls": {
    "schema_version": 1,
    "status": "COMPLETE_WITH_DOCUMENTED_OPERATIONAL_RETRY",
    "OpenAI_calls": 0,
    "GPT_evaluator_calls": 0,
    "Qwen_reader_calls": 0,
    "Ollama_calls": 0,
    "BGE_dense_encodes": 0,
    "BGE_sparse_encodes": 0,
    "BGE_scoring_calls": 0,
    "multi_vector_calls": 0,
    "ColPali_calls": 0,
    "OCR_calls": 0,
    "external_payloads": 0,
    "PyMuPDF_unique_physical_pages": 1225,
    "PyMuPDF_page_probes_all_passes": 2450,
    "completed_probe_passes": 2,
    "operational_retry_count": 1,
    "get_text_mode_calls": 12250,
    "get_images_calls": 2450,
    "get_drawings_calls": 2450,
    "find_tables_calls": 2450
  },
  "deviations": {
    "schema_version": 1,
    "status": "DOCUMENTED_OPERATIONAL_RETRY_WITH_NO_SCIENTIFIC_CHANGE",
    "count": 1,
    "items": [
      {
        "type": "POST_PROBE_AGGREGATION_KEYERROR",
        "cause": "sample-level proxy attempted to dereference preregistered out-of-range page label",
        "fix": "skip invalid labels already frozen in current_gold_pages; no proxy definition or gate change",
        "deterministic_full_probe_retry": true,
        "quality_outcomes_used": false
      }
    ],
    "frozen_data_limitations": [
      {
        "type": "OUT_OF_RANGE_GOLD_PAGE_LABEL",
        "F0_samples": 8,
        "F0_page_instances": 11,
        "treatment": "preserved; not manually remapped; not probed; sample assigned R3; not counted recoverable"
      },
      {
        "type": "OUT_OF_RANGE_GOLD_PAGE_LABEL",
        "reference632_page_instances": 1,
        "treatment": "preserved and excluded only from page-probe comparison denominator"
      }
    ],
    "manual_page_classifications": 0,
    "answer_string_analyses": 0,
    "QA_outcomes_used": 0,
    "package_changes": 0,
    "unsupported_modality_claims": 0
  },
  "audit_lock_sha256": "8bcbaa55f579c85bdd15a91dd6a4b8246c767baaf51441d04d79992e70af0171",
  "decision": "TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_LIMITED",
  "recommendation": "TEXT-A3-V2-P1E-OCR-PRE — SELECTIVE NO-NATIVE-TEXT PAGE AUDIT"
}
```

Recommended next milestone (not launched): `TEXT-A3-V2-P1E-OCR-PRE — SELECTIVE NO-NATIVE-TEXT PAGE AUDIT`

STOP.
