param(
    [string]$RepoRoot = (Resolve-Path "$PSScriptRoot\..\..").Path
)

$ErrorActionPreference = "Stop"

function Find-Executable {
    param(
        [string]$Name,
        [string[]]$SearchRoots
    )

    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    foreach ($root in $SearchRoots) {
        if (-not (Test-Path $root)) {
            continue
        }
        $match = Get-ChildItem -Path $root -Recurse -Filter $Name -ErrorAction SilentlyContinue |
            Select-Object -First 1 -ExpandProperty FullName
        if ($match) {
            return $match
        }
    }

    throw "Cannot find $Name. Install it first or restart PowerShell after winget install."
}

$nginxExe = Find-Executable "nginx.exe" @(
    "$env:LOCALAPPDATA\Microsoft\WinGet\Packages",
    "C:\nginx",
    "C:\tools"
)
$cloudflaredExe = Find-Executable "cloudflared.exe" @(
    "C:\Program Files",
    "C:\Program Files (x86)",
    "$env:LOCALAPPDATA\Microsoft\WinGet\Packages"
)

$nginxRoot = Split-Path $nginxExe -Parent
$nginxConf = Join-Path $nginxRoot "conf\nginx.conf"
$demoConf = Join-Path $RepoRoot "deploy\nginx\dqas-demo.conf"
$logDir = Join-Path $RepoRoot "deploy\cloudflared"
$tunnelOut = Join-Path $logDir "quick-tunnel.out.log"
$tunnelErr = Join-Path $logDir "quick-tunnel.err.log"

New-Item -ItemType Directory -Force $logDir | Out-Null

if (-not (Test-Path $nginxConf)) {
    throw "Nginx config not found: $nginxConf"
}

$backup = Join-Path $nginxRoot ("conf\nginx.conf.backup-" + (Get-Date -Format "yyyyMMddHHmmss"))
Copy-Item -LiteralPath $nginxConf -Destination $backup -Force
Copy-Item -LiteralPath $demoConf -Destination $nginxConf -Force

& $nginxExe -p "$nginxRoot\" -t

$nginxListening = Get-NetTCPConnection -LocalPort 80 -State Listen -ErrorAction SilentlyContinue
if ($nginxListening) {
    & $nginxExe -p "$nginxRoot\" -s reload
} else {
    Start-Process -FilePath $nginxExe -ArgumentList @("-p", "$nginxRoot\") -WorkingDirectory $nginxRoot -WindowStyle Hidden
}

Remove-Item -LiteralPath $tunnelOut, $tunnelErr -ErrorAction SilentlyContinue
Start-Process -FilePath $cloudflaredExe `
    -ArgumentList @("tunnel", "--url", "http://localhost:80") `
    -RedirectStandardOutput $tunnelOut `
    -RedirectStandardError $tunnelErr `
    -WindowStyle Hidden

Start-Sleep -Seconds 8

$url = $null
if (Test-Path $tunnelErr) {
    $url = Select-String -Path $tunnelErr -Pattern "https://.*trycloudflare.com" |
        Select-Object -First 1 |
        ForEach-Object { $_.Matches.Value }
}

Write-Host "Nginx is running on http://localhost/"
if ($url) {
    Write-Host "Public URL: $url"
} else {
    Write-Host "Cloudflare tunnel started. URL not found yet; check $tunnelErr"
}
