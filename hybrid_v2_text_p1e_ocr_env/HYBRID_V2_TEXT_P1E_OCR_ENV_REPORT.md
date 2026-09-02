# HYBRID-V2-TEXT-P1E-OCR-ENV

Environment engineering only. No MMLongBench page was OCR'd. No OCR quality comparison was performed.

```json
{
  "preregistration_commit": "b9b217a7e71fe0d34b4452a93a5b4ed9b7a9b654",
  "environment": "D:\\LuanVan_OCR\\hybrid_v2_text_p1e_ocr_env\\.venv_ocr",
  "installed": [
    "PaddleOCR",
    "Tesseract"
  ],
  "ready": [
    "PaddleOCR",
    "Tesseract"
  ],
  "decision": "TEXT_A3_V2_P1E_OCR_ENV_READY",
  "readiness": "OCR_ENV_TWO_ENGINE_READY",
  "next": "TEXT-A3-V2-P1E-OCR-1 — SELECTIVE LOCAL OCR EXTRACTION SHOOTOUT",
  "lock_sha256": "5a28286e519f1c92ad0583d1c3344e34a4e4f9577c877b0f6c15b8c50c28dee8",
  "acceptance": "59/59 PASS",
  "storage": {
    "schema_version": 1,
    "status": "COMPLETE",
    "OCR_virtual_environment_bytes": 3992626137,
    "OCR_virtual_environment_file_count": 26974,
    "Paddle_model_checkpoint_bytes": 96372984,
    "Paddle_model_file_count": 30,
    "Tesseract_tree_bytes": 249434472,
    "Tesseract_tree_file_count": 131,
    "Tesseract_tessdata_bytes": 15109185,
    "total_OCR_environment_bytes": 4338433593,
    "heavy_root": "D:\\LuanVan_OCR\\hybrid_v2_text_p1e_ocr_env",
    "drive_free_bytes_after_setup": 207160090624
  },
  "calls": {
    "schema_version": 1,
    "status": "COMPLETE",
    "OpenAI_calls": 0,
    "GPT_calls": 0,
    "Qwen_calls": 0,
    "Ollama_calls": 0,
    "BGE_calls": 0,
    "ColPali_calls": 0,
    "MMLongBench_OCR_recognition_calls": 0,
    "MMLongBench_OCR_text_outputs": 0,
    "PaddleOCR_synthetic_calls": 4,
    "Tesseract_synthetic_calls": 4,
    "synthetic_OCR_calls_total": 8,
    "package_install_invocations": 4,
    "pip_install_invocations": 3,
    "winget_install_invocations": 1,
    "model_repository_downloads": 2,
    "external_inference_calls": 0,
    "dataset_uploads": 0,
    "benchmark_page_reads_for_OCR": 0
  }
}
```

Runtime limitation: Paddle binary reports compiled cuDNN 9.9 while installed official dependency is cuDNN 9.5.1; both synthetic GPU runs succeeded; carry as pilot limitation.

STOP.
