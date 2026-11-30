@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0STOP_FINAL_PROJECT.ps1"
if errorlevel 1 pause

