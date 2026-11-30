param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$apiPython = Join-Path $PSScriptRoot '.venv_api\Scripts\python.exe'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath $apiPython)) { throw "Missing API environment: $apiPython" }
# Preserve existing benchmark runs and translation downloads on this machine.
# Visual page caches and runtime logs are isolated under this deployment.
$env:AI_STORAGE_DIR = 'C:\Users\Admin\Documents\LuanVan\Code\BEAI\storage'
$env:VISUAL_STORAGE_DIR = Join-Path $PSScriptRoot 'storage'
$env:PDF_TRANSLATION_OUTPUT_DIR = 'C:\Users\Admin\Documents\LuanVan\Code\BEAI\storage\translations'
$env:MARKDOWN_TRANSLATION_OUTPUT_DIR = 'C:\Users\Admin\Documents\LuanVan\Code\BEAI\storage\translations'
$env:RAG_ENGINE = 'colpali_c3_qwen3'
$env:AI_DEVICE = 'auto'
$env:HF_LOCAL_FILES_ONLY = 'true'
$env:RERANKER_ENABLED = 'false'
$env:VISUAL_INDEX_ON_UPLOAD = 'false'
$env:VISUAL_FAST_MODE_TEXT_RAG = 'true'
$env:VISUAL_MAX_NEW_TOKENS = '1024'
$env:VISUAL_HISTORY_MESSAGES = '12'
$env:VISUAL_READER_MODEL_PATH = 'C:\Users\Admin\Documents\LuanVan\Code\.local-models\Qwen3-VL-8B-Instruct'
$env:VISUAL_RETRIEVER_BACKBONE_PATH = 'C:\Users\Admin\Documents\LuanVan\Code\.local-models\colpaligemma-3b-pt-448-base'
$env:VISUAL_RETRIEVER_ADAPTER_PATH = 'C:\Users\Admin\Documents\LuanVan\Code\.local-models\colpali-v1.2'
$env:CONTEXT_CHUNK_MAX_CHARS = '1600'
& $apiPython -m uvicorn app.main:app --host 0.0.0.0 --port $Port --workers 1
exit $LASTEXITCODE
