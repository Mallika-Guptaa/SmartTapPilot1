@echo off
setlocal

set "SMARTTAP_PROJECT=D:\SmartTap\app"
set "SMARTTAP_VENV=D:\SmartTap\venv"
set "SMARTTAP_ENV=D:\SmartTap\smarttap.env"
set "SMARTTAP_LOG_DIR=D:\SmartTap\logs"

if not exist "%SMARTTAP_LOG_DIR%" mkdir "%SMARTTAP_LOG_DIR%"

powershell.exe -NoProfile -ExecutionPolicy Bypass ^
  -File "%SMARTTAP_PROJECT%\deploy\start-api.ps1" ^
  -ProjectRoot "%SMARTTAP_PROJECT%" ^
  -VenvPath "%SMARTTAP_VENV%" ^
  -EnvironmentFile "%SMARTTAP_ENV%" ^
  >> "%SMARTTAP_LOG_DIR%\smarttap-api.log" 2>&1

exit /b %ERRORLEVEL%
