$ErrorActionPreference = 'Stop'
$deployment = Split-Path -Parent $PSScriptRoot
$workspace = 'C:\Users\Admin\Documents\LuanVan\Code'
$validation = Join-Path $deployment 'validation'
New-Item -ItemType Directory -Force -Path $validation | Out-Null
$env:AI_STORAGE_DIR = Join-Path $validation 'server-storage'
$env:VISUAL_STORAGE_DIR = Join-Path $validation 'server-storage'
$env:QDRANT_COLLECTION = 'dqas_c3_validation_20260909'
$env:WARMUP_ON_STARTUP = 'false'
$env:AI_DEVICE = 'cpu'
$env:HF_LOCAL_FILES_ONLY = 'true'
$env:RAG_ENGINE = 'colpali_c3_qwen3'
$ai = Start-Process -FilePath "$workspace\BEAI\.venv\Scripts\python.exe" -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000','--workers','1' -WorkingDirectory $deployment -WindowStyle Hidden -PassThru -RedirectStandardOutput "$validation\api.log" -RedirectStandardError "$validation\api.err.log"
$env:DB_NAME = 'dqas_c3_validation_20260909'
$env:ADMIN_USERNAME = 'c3validation'
$env:ADMIN_EMAIL = 'c3validation@localhost.test'
$env:ADMIN_PASSWORD = [guid]::NewGuid().ToString('N')
$env:AI_SERVICE_BASE_URL = 'http://127.0.0.1:8000'
$env:STORAGE_ROOT = Join-Path $validation 'java-documents'
$credentials = @{ usernameOrEmail = $env:ADMIN_USERNAME; password = $env:ADMIN_PASSWORD }
$credentials | ConvertTo-Json | Set-Content -LiteralPath "$validation\test-credentials.local.json" -Encoding UTF8
$java = Start-Process -FilePath 'C:\Program Files\Java\jdk21\bin\java.exe' -ArgumentList '-jar',"$workspace\BE\build\libs\DQAS-0.0.1-SNAPSHOT.jar" -WorkingDirectory "$workspace\BE" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$validation\java.log" -RedirectStandardError "$validation\java.err.log"
$env:NEXT_PUBLIC_API_BASE_URL = 'http://localhost:8080'
$env:NEXT_PUBLIC_AI_API_BASE_URL = 'http://localhost:8000'
$fe = Start-Process -FilePath 'C:\Program Files\nodejs\node.exe' -ArgumentList "$workspace\FE\node_modules\next\dist\bin\next",'dev','-p','3000' -WorkingDirectory "$workspace\FE" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$validation\fe.log" -RedirectStandardError "$validation\fe.err.log"
@{ ai = $ai.Id; java = $java.Id; fe = $fe.Id } | ConvertTo-Json | Set-Content -LiteralPath "$validation\service-pids.json"
Write-Output 'Validation services launched with isolated database and collection.'
