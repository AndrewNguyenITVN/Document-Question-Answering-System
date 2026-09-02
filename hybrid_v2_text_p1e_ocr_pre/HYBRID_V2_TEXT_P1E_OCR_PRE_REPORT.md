# HYBRID-V2-TEXT-P1E-OCR-PRE Selective OCR Preflight

Scientific decision: `TEXT_A3_V2_P1E_OCR_PRE_READY_FOR_SELECTIVE_OCR_PILOT`

Operational state: `OCR_ENVIRONMENT_SETUP_REQUIRED`

- MMLONGBENCH_BENCHMARK_TUNED
- POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION
- EVIDENCE_LABEL_GUIDED_OCR_PREFLIGHT
- NOT_INDEPENDENT_CONFIRMATION
- NO_EXTERNAL_GENERALIZATION_CLAIM
- EVIDENCE_LABEL_GUIDED_OCR_DEVELOPMENT
- NOT_DEPLOYABLE_GOLD_TRIGGER
- NO_MANUAL_DOCUMENT_CLASSIFICATION
- NO_OCR_RECOGNITION
- NO_QA_OUTCOME_USE
- NO_RETRIEVAL_TREATMENT
- SELECTIVE_OFFLINE_INGESTION_STUDY

No OCR recognition or text generation occurred. Gold labels define a benchmark-development population only and are forbidden as a deployment trigger.

```json
{
  "preregistration_commit": "b8cab2c1fb7a120895414a2e568dee0017c2ef55",
  "R0": {
    "n": 198,
    "sample_list_sha256": "cc793b75b6a465b029aeab9a758f4f57a1ecbae27306bfe8906e5cd9c822810f"
  },
  "R3": {
    "n": 8,
    "invalid_label_instances": 11,
    "manifest_sha256": "a6297e8bbe6a6d9ac692da8a2e468998a5d6afd4285ecc44452a66f4388045cc",
    "manual_remapping": false
  },
  "pages": {
    "sample_page_instances": 441,
    "unique_document_pages": 369,
    "duplicate_excess": 72,
    "manifest_sha256": "b138b64d81c2f6aef8a1ce965656ee3c2f8c9d931c17ecadd5a191c7787da11f"
  },
  "environment": {
    "schema_version": 1,
    "status": "LOCAL_ENVIRONMENT_INSPECTED",
    "created_utc": "2026-09-02T08:32:20.228573+00:00",
    "OS": {
      "platform": "Windows-10-10.0.26200-SP0",
      "system": "Windows",
      "release": "10",
      "machine": "AMD64"
    },
    "Python": {
      "version": "3.10.8 (tags/v3.10.8:aaaf517, Oct 11 2022, 16:50:30) [MSC v.1933 64 bit (AMD64)]",
      "executable": "C:\\Users\\Admin\\Documents\\LuanVan\\Code\\b0_bge_m3_test\\.venv\\Scripts\\python.exe"
    },
    "PyMuPDF": {
      "version": "1.25.3",
      "package_path": "C:\\Users\\Admin\\Documents\\LuanVan\\Code\\b0_bge_m3_test\\.venv\\Lib\\site-packages\\fitz\\__init__.py"
    },
    "GPU": {
      "name": "NVIDIA GeForce RTX 3060",
      "VRAM_total_bytes": 12884377600,
      "VRAM_total_GiB": 11.99951171875,
      "device_count": 1
    },
    "CUDA_available": true,
    "PyTorch_version": "2.6.0+cu126",
    "torch_CUDA_version": "12.6",
    "cuDNN_version": 90501,
    "stress_test_run": false
  },
  "inventory": {
    "schema_version": 1,
    "status": "INSPECTION_ONLY_NO_MODEL_LOAD",
    "candidates": [
      {
        "candidate": "Tesseract",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "pytesseract": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "PaddleOCR",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "paddleocr": false,
          "paddle": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "EasyOCR",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "easyocr": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "RapidOCR",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "rapidocr": false,
          "rapidocr_onnxruntime": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "ONNXRuntime",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "onnxruntime": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "NOT_APPLICABLE",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "Surya OCR",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "surya": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      },
      {
        "candidate": "DocTR",
        "PACKAGE_PRESENT": false,
        "PACKAGE_VERSIONS": {},
        "MODULE_DISCOVERY": {
          "doctr": false
        },
        "EXECUTABLE_PRESENT": false,
        "EXECUTABLE_PATH": null,
        "EXECUTABLE_VERSION": null,
        "LOCAL_MODEL_ASSETS_STATUS": "LOCAL_MODEL_ASSETS_NOT_FOUND",
        "LOCAL_ASSET_PATHS": [],
        "EXECUTABLE_ASSETS": [],
        "GPU_CAPABLE_IN_CURRENT_ENVIRONMENT": false,
        "readiness": "NOT_INSTALLED",
        "model_loaded": false,
        "recognition_run": false
      }
    ],
    "OCR_environment_operational_state": "OCR_ENVIRONMENT_SETUP_REQUIRED",
    "recommended_future_candidates_operational_only": [],
    "candidate_count_max_two": true,
    "package_imports_for_inventory": false,
    "model_downloads": 0,
    "recognition_calls": 0
  },
  "renderability": {
    "attempted": 369,
    "success": 369,
    "failure": 0,
    "PRIMARY_RENDER_SUCCESS_RATE": 1.0,
    "failures": []
  },
  "dedup": {
    "schema_version": 1,
    "status": "COMPLETE",
    "primary_unique_document_pages": 369,
    "successful_render_pages": 369,
    "unique_canonical_render_hashes": 366,
    "duplicate_render_excess": 3,
    "duplicate_hash_groups_gt1": 3,
    "largest_duplicate_group": 2,
    "duplicate_groups": [
      {
        "canonical_render_sha256": "5fa0f6840a76f6f648f5cd1fd993a5f9fe1594dafa16d03da0d8cbf71b4dc13d",
        "page_count": 2,
        "page_identities": [
          "80bcbb5f45fd901aa8e9ff0939f32efb7464ee5f04a7f4cbf51813d47af5bbb6",
          "c3defc0696ce56cf080d143d0c1beb3f6662247ea6dd74d91637dcf07014075e"
        ]
      },
      {
        "canonical_render_sha256": "76771b1410c71d89430a90f2b78f27b43d230f1f69e55802ade923c2f0b262a4",
        "page_count": 2,
        "page_identities": [
          "bb7752c33e5abd6188ff0a23022a31b9975ee572431b848bac0a6f35b88c70cd",
          "ef726871380e119433af8842bb49908192cc4e41a40b0bf143a9844d8543eb02"
        ]
      },
      {
        "canonical_render_sha256": "d1620fbd7f991a4ea0b906cb69e150c60bfe369aacadcb906f226e75a1ffe31b",
        "page_count": 2,
        "page_identities": [
          "5e789e7fdf66a851b6b9259f47ee01920faebb6ec1d462347febbad2dfbfe768",
          "bc47eabc3f4301a088ada4b2a49787f3c724a1f3a3290dc1cd313d2cc7ba0cfd"
        ]
      }
    ],
    "exact_hash_only": true,
    "perceptual_similarity_used": false,
    "near_duplicates_merged": false
  },
  "embedded": {
    "image_object_count_distribution": {
      "n": 369,
      "mean": 1.9457994579945799,
      "median": 1.0,
      "P25_nearest_rank": 1.0,
      "P75_nearest_rank": 1.0,
      "P90_nearest_rank": 1.0,
      "P95_nearest_rank": 14.0,
      "min": 0.0,
      "max": 27.0
    },
    "pages_with_any_image_object": 362,
    "DOMINANT_EMBEDDED_RASTER_PROXY_count": 334,
    "DOMINANT_EMBEDDED_RASTER_PROXY_rate": 0.9051490514905149
  },
  "effective_DPI": {
    "schema_version": 1,
    "status": "DESCRIPTIVE_PROXY_ONLY",
    "n": 334,
    "distribution": {
      "n": 334,
      "mean": 96.181460824542,
      "median": 96.0,
      "P25_nearest_rank": 96.0,
      "P75_nearest_rank": 96.0,
      "P90_nearest_rank": 96.0,
      "P95_nearest_rank": 96.0,
      "min": 72.0,
      "max": 150.42173690124832
    },
    "threshold_counts": {
      "lt_100": 332,
      "100_149": 0,
      "150_199": 2,
      "200_299": 0,
      "gte_300": 0
    },
    "render_DPI_not_used_to_upscale_source_metric": true
  },
  "geometry": {
    "0": 368,
    "90": 0,
    "180": 0,
    "270": 1,
    "other": 0
  },
  "image_statistics": {
    "grayscale_mean": {
      "n": 369,
      "mean": 196.65957685796502,
      "median": 220.325615234375,
      "P25_nearest_rank": 176.7992298296882,
      "P75_nearest_rank": 234.75681484375,
      "P90_nearest_rank": 242.40698090277778,
      "P95_nearest_rank": 247.2460128980505,
      "min": 2.8037234375,
      "max": 253.9777109375
    },
    "grayscale_std": {
      "n": 369,
      "mean": 57.26859435502673,
      "median": 56.282287972841665,
      "P25_nearest_rank": 44.26578186670537,
      "P75_nearest_rank": 67.57017649991863,
      "P90_nearest_rank": 81.99374415389558,
      "P95_nearest_rank": 98.37015242317308,
      "min": 8.204154678899645,
      "max": 112.96619167526259
    },
    "near_white_fraction_gte_245": {
      "n": 369,
      "mean": 0.5592197079272804,
      "median": 0.6795108072916667,
      "P25_nearest_rank": 0.24927916666666666,
      "P75_nearest_rank": 0.8024759114583333,
      "P90_nearest_rank": 0.8932875,
      "P95_nearest_rank": 0.9308194444444444,
      "min": 0.0,
      "max": 0.9949075520833334
    },
    "near_black_fraction_lte_10": {
      "n": 369,
      "mean": 0.03634911653476269,
      "median": 0.006913932291666667,
      "P25_nearest_rank": 0.0005638110777609756,
      "P75_nearest_rank": 0.019625757575757574,
      "P90_nearest_rank": 0.03830104166666667,
      "P95_nearest_rank": 0.09176444444444444,
      "min": 0.0,
      "max": 0.9588571614583333
    },
    "Shannon_grayscale_entropy_bits": {
      "n": 369,
      "mean": 3.3897373710785654,
      "median": 3.08347276289061,
      "P25_nearest_rank": 2.2487433355331583,
      "P75_nearest_rank": 4.36266400720792,
      "P90_nearest_rank": 6.14294146852906,
      "P95_nearest_rank": 6.889693608616126,
      "min": 0.11805800127953123,
      "max": 7.780680700596377
    }
  },
  "workload": {
    "schema_version": 1,
    "status": "COMPLETE",
    "SAMPLE_PAGE_INSTANCE_WORKLOAD": 441,
    "UNIQUE_DOCUMENT_PAGE_WORKLOAD": 369,
    "EXACT_RENDER_DEDUP_WORKLOAD": 366,
    "render_failures_not_silently_removed": 0,
    "future_policy": "selective R0 pages only; gold labels are benchmark-development population and forbidden as deployment trigger"
  },
  "storage": {
    "schema_version": 1,
    "status": "UNCOMPRESSED_RGB_PROJECTION",
    "bytes_per_successful_page": {
      "n": 369,
      "mean": 22169212.284552846,
      "median": 23040000.0,
      "P25_nearest_rank": 21753600.0,
      "P75_nearest_rank": 23040000.0,
      "P90_nearest_rank": 23760000.0,
      "P95_nearest_rank": 26093847.0,
      "min": 12983250.0,
      "max": 67355388.0
    },
    "projected_uncompressed_bytes_unique_document_pages": 8180439333,
    "projected_uncompressed_bytes_exact_render_dedup": 8111319333,
    "all_renders_retained_on_disk": false,
    "stream_page_by_page_supported": true,
    "PNG_statistics": "NOT_COMPUTED_OPTIONAL"
  },
  "engineering": {
    "schema_version": 1,
    "status": "COMPLETE",
    "primary_unique_pages_attempted": 369,
    "total_render_wall_seconds": 53.16165709999768,
    "render_latency_ms": {
      "n": 369,
      "mean": 142.71868428179576,
      "median": 140.86020000104327,
      "P25_nearest_rank": 136.9635000010021,
      "P75_nearest_rank": 142.83330000034766,
      "P90_nearest_rank": 154.93699999933597,
      "P95_nearest_rank": 241.0500999976648,
      "min": 101.68880000128411,
      "max": 385.35740000224905
    },
    "temporary_render_files_written": 0,
    "model_load": false,
    "deployment_reader_latency_claim": false
  },
  "calls": {
    "schema_version": 1,
    "status": "COMPLETE",
    "OpenAI_calls": 0,
    "GPT_calls": 0,
    "Qwen_calls": 0,
    "Ollama_calls": 0,
    "BGE_dense_encodes": 0,
    "BGE_sparse_encodes": 0,
    "BGE_scoring_calls": 0,
    "ColPali_calls": 0,
    "multi_vector_calls": 0,
    "OCR_recognition_calls": 0,
    "OCR_text_outputs_generated": 0,
    "external_payloads": 0,
    "PyMuPDF_page_renders": 369,
    "PyMuPDF_image_metadata_probes": 369,
    "package_installs": 0,
    "package_upgrades": 0,
    "model_downloads": 0
  },
  "decision": "TEXT_A3_V2_P1E_OCR_PRE_READY_FOR_SELECTIVE_OCR_PILOT",
  "operational": "OCR_ENVIRONMENT_SETUP_REQUIRED",
  "candidates": [],
  "next": "TEXT-A3-V2-P1E-OCR-ENV — PINNED LOCAL OCR ENVIRONMENT SETUP",
  "lock_sha": "6fda3cdd7452aa17c989004e40a567999eff6b54ff43a304b63c3555908cd185"
}
```

Recommended next milestone (not launched): `TEXT-A3-V2-P1E-OCR-ENV — PINNED LOCAL OCR ENVIRONMENT SETUP`

STOP.
