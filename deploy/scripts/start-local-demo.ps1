param(
    [string]$RepoRoot = (Resolve-Path "$PSScriptRoot\..\..").Path
)

$ErrorActionPreference = "Stop"

$beai = Join-Path $RepoRoot "BEAI"
$be = Join-Path $RepoRoot "BE"
$fe = Join-Path $RepoRoot "FE"
$feDemoEnv = Join-Path $RepoRoot "deploy\env\fe.demo.env"
$feEnvLocal = Join-Path $fe ".env.local"

Copy-Item -LiteralPath $feDemoEnv -Destination $feEnvLocal -Force

Start-Process powershell -WindowStyle Normal -WorkingDirectory $beai -ArgumentList @(
    "-NoExit",
    "-Command",
    ".\.venv\Scripts\activate; uvicorn app.main:app --host 0.0.0.0 --port 8000"
)

Start-Process powershell -WindowStyle Normal -WorkingDirectory $be -ArgumentList @(
    "-NoExit",
    "-Command",
    ".\gradlew.bat bootRun"
)

Start-Process powershell -WindowStyle Normal -WorkingDirectory $fe -ArgumentList @(
    "-NoExit",
    "-Command",
    "npm run dev"
)

Write-Host "Started BEAI :8000, BE :8080, FE :3000."
Write-Host "Start Nginx separately, then open http://localhost/"
