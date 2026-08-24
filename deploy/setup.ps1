[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$VenvPath = "D:\SmartTap\app\.venv-local",
    [string]$PythonCommand = "python",
    [switch]$BuildWeb
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ProjectRoot)) {
    throw "SmartTap project directory not found: $ProjectRoot"
}

$requirementsPath = Join-Path $ProjectRoot "requirements-prod.txt"
if (-not (Test-Path $requirementsPath)) {
    throw "Production requirements file not found: $requirementsPath"
}

Write-Host "Creating the SmartTap virtual environment at $VenvPath"
& $PythonCommand -m venv $VenvPath

$venvPython = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Virtual-environment Python was not created at $venvPython"
}

Write-Host "Installing SmartTap production dependencies"
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r $requirementsPath

if ($BuildWeb) {
    $webRoot = Join-Path $ProjectRoot "web"
    Write-Host "Building the SmartTap React frontend"
    Push-Location $webRoot
    try {
        npm ci
        npm test
        npm run build
    }
    finally {
        Pop-Location
    }
}

Write-Host "SmartTap setup completed successfully."

