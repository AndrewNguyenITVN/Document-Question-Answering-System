param(
    [string]$Model = "gpt-4o-2024-08-06"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot ".env"))) {
    throw "Missing $ProjectRoot\.env. Copy .env.example to .env and add OPENAI_API_KEY first."
}

Push-Location $ProjectRoot
try {
    & $Python -m b1_m3docrag.cli extract-openai-answers `
        --input outputs\oracle_reader_predictions.jsonl `
        --output outputs\oracle_reader_openai_extracted.jsonl `
        --model $Model
    if ($LASTEXITCODE -ne 0) { throw "3B OpenAI extraction failed." }

    & $Python -m b1_m3docrag.cli extract-openai-answers `
        --input outputs\oracle_7b_predictions.jsonl `
        --output outputs\oracle_7b_openai_extracted.jsonl `
        --model $Model
    if ($LASTEXITCODE -ne 0) { throw "7B OpenAI extraction failed." }

    & $Python -m b1_m3docrag.cli compare-readers `
        --reader-3b-input outputs\oracle_reader_openai_extracted.jsonl `
        --reader-7b-input outputs\oracle_7b_openai_extracted.jsonl `
        --reader-3b-telemetry outputs\oracle_3b_ablation_predictions.jsonl `
        --registry audit\smoke50_page_corrections.json `
        --metrics-3b-output outputs\oracle_reader_openai_metrics.json `
        --metrics-7b-output outputs\oracle_7b_openai_metrics.json `
        --comparison-output outputs\oracle_3b_vs_7b_openai.json `
        --prediction-field api_extracted_answer
    if ($LASTEXITCODE -ne 0) { throw "OpenAI reader comparison failed." }
}
finally {
    Pop-Location
}
