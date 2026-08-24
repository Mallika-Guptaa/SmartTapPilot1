[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$VenvPath = "",
    [string]$PythonCommand = "python"
)

$ErrorActionPreference = "Stop"

if (-not $VenvPath) {
    $VenvPath = Join-Path $ProjectRoot ".venv-local"
}

if (-not (Test-Path $ProjectRoot)) {
    throw "SmartTap project directory not found: $ProjectRoot"
}

$requirementsPath = Join-Path $ProjectRoot "requirements-prod.txt"
if (-not (Test-Path $requirementsPath)) {
    throw "SmartTap requirements file not found: $requirementsPath"
}

$webIndex = Join-Path $ProjectRoot "web\dist\index.html"
if (-not (Test-Path $webIndex)) {
    throw "The compiled localhost frontend is missing: $webIndex"
}

$venvPython = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating the local SmartTap virtual environment at $VenvPath"
    & $PythonCommand -m venv $VenvPath
}

if (-not (Test-Path $venvPython)) {
    throw "Virtual-environment Python was not created at $venvPython"
}

Write-Host "Installing SmartTap dependencies"
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r $requirementsPath

Write-Host ""
Write-Host "Local SmartTap setup completed."
Write-Host "OpenET data is optional for this testing package."
Write-Host "Run deploy\start-local-test.ps1 to start the application."
