$ErrorActionPreference = "SilentlyContinue"

Get-Process cloudflared | Stop-Process

$nginxExe = Get-Command nginx.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (-not $nginxExe) {
    $nginxExe = Get-ChildItem -Path "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter nginx.exe -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}

if ($nginxExe) {
    $nginxRoot = Split-Path $nginxExe -Parent
    & $nginxExe -p "$nginxRoot\" -s stop
}

Write-Host "Stopped cloudflared and Nginx."
