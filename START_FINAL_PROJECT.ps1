[CmdletBinding()]
param(
    [switch]$CheckOnly,
    [switch]$SkipInfrastructure
)

$ErrorActionPreference = 'Stop'

$ProjectRoot = 'C:\Users\Admin\Documents\LuanVan\Code'
$FrontendRoot = Join-Path $ProjectRoot 'FE'
$BackendRoot = Join-Path $ProjectRoot 'BE'
$AiRoot = 'D:\BEAI_C3_QWEN3'
$RuntimeRoot = Join-Path $ProjectRoot '.final-runtime'
$LogRoot = Join-Path $RuntimeRoot 'logs'
$PidFile = Join-Path $RuntimeRoot 'pids.json'

function Write-Step([string]$Message) {
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

function Assert-Path([string]$Path, [string]$Description) {
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Missing $Description at: $Path"
    }
}

function Get-CommandPath([string]$Name) {
    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $command) {
        throw "Required command is not installed or not in PATH: $Name"
    }
    return $command.Source
}

function Test-TcpPort([int]$Port) {
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        if (-not $task.Wait(1000)) {
            return $false
        }
        return $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-TcpPort([int]$Port, [int]$TimeoutSeconds, [string]$Name) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-TcpPort $Port) {
            Write-Host "$Name is listening on port $Port." -ForegroundColor Green
            return
        }
        Start-Sleep -Seconds 2
    }
    throw "$Name did not open port $Port within $TimeoutSeconds seconds."
}

function Wait-Http([string]$Url, [int]$TimeoutSeconds, [string]$Name) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                Write-Host "$Name is ready: $Url" -ForegroundColor Green
                return
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    throw "$Name did not become ready within $TimeoutSeconds seconds. Check $LogRoot."
}

function Test-DockerEngine([string]$DockerExe) {
    & $DockerExe info *> $null
    return $LASTEXITCODE -eq 0
}

function Start-DockerEngine([string]$DockerExe) {
    if (Test-DockerEngine $DockerExe) {
        return
    }

    $dockerDesktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    Assert-Path $dockerDesktop 'Docker Desktop'
    Write-Host 'Starting Docker Desktop...'
    Start-Process -FilePath $dockerDesktop -WindowStyle Hidden | Out-Null

    $deadline = (Get-Date).AddMinutes(3)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 5
        if (Test-DockerEngine $DockerExe) {
            Write-Host 'Docker engine is ready.' -ForegroundColor Green
            return
        }
    }
    throw 'Docker Desktop did not become ready within 3 minutes.'
}

function Ensure-Container(
    [string]$DockerExe,
    [string]$Name,
    [string[]]$CreateArguments,
    [int]$Port
) {
    & $DockerExe container inspect $Name *> $null
    if ($LASTEXITCODE -eq 0) {
        $running = (& $DockerExe inspect -f '{{.State.Running}}' $Name 2>$null).Trim()
        if ($running -ne 'true') {
            Write-Host "Starting existing container $Name..."
            & $DockerExe start $Name | Out-Null
            if ($LASTEXITCODE -ne 0) {
                throw "Cannot start Docker container $Name."
            }
        }
    } else {
        Write-Host "Creating container $Name..."
        & $DockerExe @CreateArguments
        if ($LASTEXITCODE -ne 0) {
            throw "Cannot create Docker container $Name."
        }
    }
    Wait-TcpPort -Port $Port -TimeoutSeconds 120 -Name $Name
}

function Start-LoggedProcess(
    [string]$Name,
    [string]$FilePath,
    [string[]]$ArgumentList,
    [string]$WorkingDirectory
) {
    $stdout = Join-Path $LogRoot "$Name.out.log"
    $stderr = Join-Path $LogRoot "$Name.err.log"
    $process = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr `
        -WindowStyle Hidden `
        -PassThru
    Write-Host "Started $Name (PID $($process.Id)). Logs: $stdout"
    return $process
}

Write-Step 'Checking final-project paths'
Assert-Path $FrontendRoot 'frontend source'
Assert-Path (Join-Path $FrontendRoot 'package.json') 'frontend package.json'
Assert-Path $BackendRoot 'Java backend source'
Assert-Path (Join-Path $BackendRoot 'gradlew.bat') 'Gradle wrapper'
Assert-Path $AiRoot 'final AI service'
Assert-Path (Join-Path $AiRoot 'start.ps1') 'AI startup script'
Assert-Path (Join-Path $AiRoot '.venv_api\Scripts\python.exe') 'AI API environment'
Assert-Path (Join-Path $AiRoot '.venv_reader\Scripts\python.exe') 'Qwen3-VL reader environment'
Assert-Path (Join-Path $AiRoot '.venv_retriever\Scripts\python.exe') 'ColPali retriever environment'
Assert-Path (Join-Path $ProjectRoot '.local-models\Qwen3-VL-8B-Instruct') 'Qwen3-VL model'
Assert-Path (Join-Path $ProjectRoot '.local-models\colpaligemma-3b-pt-448-base') 'ColPali backbone'
Assert-Path (Join-Path $ProjectRoot '.local-models\colpali-v1.2') 'ColPali adapter'

$javaExe = Get-CommandPath 'java'
$nodeExe = Get-CommandPath 'node'
$npmCmd = Get-CommandPath 'npm.cmd'
$ollamaExe = Get-CommandPath 'ollama'
$dockerExe = Get-CommandPath 'docker'

Write-Host "FE:    $FrontendRoot"
Write-Host "BE:    $BackendRoot"
Write-Host "BEAI:  $AiRoot"
Write-Host "Java:  $javaExe"
Write-Host "Node:  $nodeExe"

if ($CheckOnly) {
    Write-Step 'Environment check completed'
    foreach ($port in 3000, 5432, 6333, 8000, 8080, 11434) {
        $state = if (Test-TcpPort $port) { 'LISTENING' } else { 'CLOSED' }
        Write-Host ("Port {0}: {1}" -f $port, $state)
    }
    exit 0
}

New-Item -ItemType Directory -Path $LogRoot -Force | Out-Null
$started = [ordered]@{}

if (-not $SkipInfrastructure) {
    Write-Step 'Starting PostgreSQL and Qdrant'
    Start-DockerEngine $dockerExe
    Ensure-Container `
        -DockerExe $dockerExe `
        -Name 'dqas-postgres' `
        -CreateArguments @(
            'run', '-d', '--name', 'dqas-postgres',
            '-e', 'POSTGRES_DB=dqas',
            '-e', 'POSTGRES_USER=postgres',
            '-e', 'POSTGRES_PASSWORD=postgres',
            '-p', '5432:5432',
            '-v', 'dqas_postgres_data:/var/lib/postgresql/data',
            'postgres:16'
        ) `
        -Port 5432
    Ensure-Container `
        -DockerExe $dockerExe `
        -Name 'dqas-qdrant' `
        -CreateArguments @(
            'run', '-d', '--name', 'dqas-qdrant',
            '-p', '6333:6333', '-p', '6334:6334',
            '-v', 'dqas_qdrant_data:/qdrant/storage',
            'qdrant/qdrant:latest'
        ) `
        -Port 6333
}

Write-Step 'Starting Ollama'
if (-not (Test-TcpPort 11434)) {
    $ollamaProcess = Start-LoggedProcess `
        -Name 'ollama' `
        -FilePath $ollamaExe `
        -ArgumentList @('serve') `
        -WorkingDirectory $ProjectRoot
    $started['ollama'] = $ollamaProcess.Id
    Wait-TcpPort -Port 11434 -TimeoutSeconds 60 -Name 'Ollama'
} else {
    Write-Host 'Ollama is already running.' -ForegroundColor Green
}

$ollamaModels = (& $ollamaExe list 2>$null | Out-String)
if ($ollamaModels -notmatch 'qwen3\.5:9b') {
    throw "Ollama model qwen3.5:9b is missing. Run: ollama pull qwen3.5:9b"
}
if ($ollamaModels -notmatch 'translategemma:4b') {
    Write-Warning 'Optional translation model translategemma:4b is missing. Translation will be unavailable until it is pulled.'
}

Write-Step 'Starting final BEAI service'
if (-not (Test-TcpPort 8000)) {
    $aiProcess = Start-LoggedProcess `
        -Name 'beai' `
        -FilePath 'powershell.exe' `
        -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $AiRoot 'start.ps1')) `
        -WorkingDirectory $AiRoot
    $started['beai'] = $aiProcess.Id
}
Wait-Http -Url 'http://localhost:8000/ai/health' -TimeoutSeconds 600 -Name 'BEAI'

Write-Step 'Starting Java backend'
if (-not (Test-TcpPort 8080)) {
    $backendProcess = Start-LoggedProcess `
        -Name 'be' `
        -FilePath 'cmd.exe' `
        -ArgumentList @('/d', '/c', 'gradlew.bat bootRun') `
        -WorkingDirectory $BackendRoot
    $started['be'] = $backendProcess.Id
}
Wait-Http -Url 'http://localhost:8080/v3/api-docs' -TimeoutSeconds 300 -Name 'Java backend'

Write-Step 'Starting frontend'
if (-not (Test-TcpPort 3000)) {
    $frontendProcess = Start-LoggedProcess `
        -Name 'fe' `
        -FilePath 'cmd.exe' `
        -ArgumentList @('/d', '/c', 'npm.cmd run dev') `
        -WorkingDirectory $FrontendRoot
    $started['fe'] = $frontendProcess.Id
}
Wait-Http -Url 'http://localhost:3000' -TimeoutSeconds 180 -Name 'Frontend'

$started | ConvertTo-Json | Set-Content -LiteralPath $PidFile -Encoding UTF8

Write-Step 'Final project is running'
Write-Host 'Frontend:       http://localhost:3000'
Write-Host 'Backend API:    http://localhost:8080'
Write-Host 'Swagger UI:     http://localhost:8080/swagger-ui.html'
Write-Host 'BEAI health:    http://localhost:8000/ai/health'
Write-Host 'Qdrant:         http://localhost:6333/dashboard'
Write-Host "Runtime logs:   $LogRoot"
Write-Host "Stop command:   $ProjectRoot\STOP_FINAL_PROJECT.cmd"

