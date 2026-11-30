@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0START_FINAL_PROJECT.ps1"
if errorlevel 1 (
  echo.
  echo Startup failed. Review the message above and the logs in .final-runtime\logs.
  pause
)

