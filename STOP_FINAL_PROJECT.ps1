[CmdletBinding()]
param(
    [switch]$KeepInfrastructure
)

$ErrorActionPreference = 'Continue'
$ProjectRoot = 'C:\Users\Admin\Documents\LuanVan\Code'
$PidFile = Join-Path $ProjectRoot '.final-runtime\pids.json'

if (Test-Path -LiteralPath $PidFile) {
    $processes = Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json
    foreach ($property in $processes.PSObject.Properties) {
        $processId = [int]$property.Value
        if (Get-Process -Id $processId -ErrorAction SilentlyContinue) {
            Write-Host "Stopping $($property.Name) process tree (PID $processId)..."
            & taskkill.exe /PID $processId /T /F | Out-Null
        }
    }
    Remove-Item -LiteralPath $PidFile -Force
}

foreach ($port in 3000, 8000, 8080) {
    $lines = netstat.exe -ano -p tcp | Select-String -Pattern "^\s*TCP\s+\S+:$port\s+\S+\s+LISTENING\s+(\d+)\s*$"
    foreach ($line in $lines) {
        $processId = [int]$line.Matches[0].Groups[1].Value
        if ($processId -gt 0 -and (Get-Process -Id $processId -ErrorAction SilentlyContinue)) {
            Write-Host "Stopping remaining process on port $port (PID $processId)..."
            & taskkill.exe /PID $processId /T /F | Out-Null
        }
    }
}

if (-not $KeepInfrastructure) {
    $docker = Get-Command docker -ErrorAction SilentlyContinue
    if ($docker) {
        foreach ($container in 'dqas-postgres', 'dqas-qdrant') {
            & $docker.Source container inspect $container *> $null
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Stopping $container..."
                & $docker.Source stop $container | Out-Null
            }
        }
    }
}

Write-Host 'Final project services have been stopped.' -ForegroundColor Green

