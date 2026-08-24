@echo off
setlocal EnableExtensions

set "PROJECT_ROOT=D:\SmartTap\app"
set "PYTHON_EXE=%PROJECT_ROOT%\.venv-local\Scripts\python.exe"
set "WEB_DIST=%PROJECT_ROOT%\web\dist"
set "LOG_DIR=%PROJECT_ROOT%\logs"
set "LOG_FILE=%LOG_DIR%\smarttap-task.log"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

echo [%DATE% %TIME%] Starting SmartTap.>>"%LOG_FILE%"

if not exist "%PYTHON_EXE%" (
    echo [%DATE% %TIME%] ERROR: Virtual environment Python was not found at %PYTHON_EXE%.>>"%LOG_FILE%"
    exit /b 1
)

if not exist "%WEB_DIST%\index.html" (
    echo [%DATE% %TIME%] ERROR: React build was not found at %WEB_DIST%\index.html.>>"%LOG_FILE%"
    exit /b 1
)

cd /d "%PROJECT_ROOT%"
if errorlevel 1 (
    echo [%DATE% %TIME%] ERROR: Could not open %PROJECT_ROOT%.>>"%LOG_FILE%"
    exit /b 1
)

set "OLLAMA_HOST=http://127.0.0.1:11434"
set "SMARTTAP_MODEL=gemma3:latest"
set "SMARTTAP_DATA_DIR=%PROJECT_ROOT%\data"
set "SMARTTAP_OUTPUT_DIR=%PROJECT_ROOT%\outputs"
set "SMARTTAP_CACHE_DIR=%PROJECT_ROOT%\cache"
set "SMARTTAP_WEB_DIST_DIR=%WEB_DIST%"
set "SMARTTAP_SERVE_WEB=true"
set "SMARTTAP_OPENET_REQUIRED=true"
set "SMARTTAP_CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:3000,http://localhost:3000,http://127.0.0.1:8000,http://localhost:8000,https://agwater.oregonstate.edu,https://agwater.org"
set "SMARTTAP_EXPOSE_INTERNAL_FILE_PATHS=false"
set "SMARTTAP_OLLAMA_TIMEOUT_SECONDS=180"
set "PYTHONUNBUFFERED=1"

if not exist "%SMARTTAP_OUTPUT_DIR%" mkdir "%SMARTTAP_OUTPUT_DIR%"
if not exist "%SMARTTAP_CACHE_DIR%" mkdir "%SMARTTAP_CACHE_DIR%"

"%PYTHON_EXE%" -m uvicorn smarttap_api:app --host 127.0.0.1 --port 8000 --workers 1 >>"%LOG_FILE%" 2>&1

set "EXIT_CODE=%ERRORLEVEL%"
echo [%DATE% %TIME%] SmartTap stopped with exit code %EXIT_CODE%.>>"%LOG_FILE%"
exit /b %EXIT_CODE%
