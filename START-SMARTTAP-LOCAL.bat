@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "VENV_PATH=%PROJECT_ROOT%.venv-local"

if not exist "%VENV_PATH%\Scripts\python.exe" (
    echo Preparing SmartTap for the first local test...
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%deploy\setup-local-test.ps1" -ProjectRoot "%PROJECT_ROOT%" -VenvPath "%VENV_PATH%"
    if errorlevel 1 (
        echo.
        echo SmartTap setup failed. Review the error above.
        pause
        exit /b 1
    )
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%deploy\start-local-test.ps1" -ProjectRoot "%PROJECT_ROOT%" -VenvPath "%VENV_PATH%"

if errorlevel 1 (
    echo.
    echo SmartTap stopped because of an error.
    pause
)

endlocal
