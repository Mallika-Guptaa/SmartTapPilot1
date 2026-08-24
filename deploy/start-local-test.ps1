[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$VenvPath = "",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

if (-not $VenvPath) {
    $VenvPath = Join-Path $ProjectRoot ".venv-local"
}

$venvPython = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Local environment not found. Run deploy\setup-local-test.ps1 first."
}

$webDist = Join-Path $ProjectRoot "web\dist"
$webIndex = Join-Path $webDist "index.html"
if (-not (Test-Path $webIndex)) {
    throw "The compiled localhost frontend is missing: $webIndex"
}

$env:OLLAMA_HOST = if ($env:OLLAMA_HOST) { $env:OLLAMA_HOST } else { "http://127.0.0.1:11434" }
$env:SMARTTAP_MODEL = if ($env:SMARTTAP_MODEL) { $env:SMARTTAP_MODEL } else { "gemma3:latest" }
$env:SMARTTAP_DATA_DIR = Join-Path $ProjectRoot "data"
$env:SMARTTAP_OUTPUT_DIR = Join-Path $ProjectRoot "outputs"
$env:SMARTTAP_CACHE_DIR = Join-Path $ProjectRoot ".cache"
$env:SMARTTAP_WEB_DIST_DIR = $webDist
$env:SMARTTAP_SERVE_WEB = "true"
$env:SMARTTAP_OPENET_REQUIRED = "false"
$env:SMARTTAP_CORS_ORIGINS = "http://127.0.0.1:$Port,http://localhost:$Port"
$env:SMARTTAP_EXPOSE_INTERNAL_FILE_PATHS = "false"
$env:SMARTTAP_OLLAMA_TIMEOUT_SECONDS = if ($env:SMARTTAP_OLLAMA_TIMEOUT_SECONDS) {
    $env:SMARTTAP_OLLAMA_TIMEOUT_SECONDS
}
else {
    "180"
}

New-Item -ItemType Directory -Force -Path $env:SMARTTAP_OUTPUT_DIR | Out-Null
New-Item -ItemType Directory -Force -Path $env:SMARTTAP_CACHE_DIR | Out-Null

Set-Location $ProjectRoot
Write-Host ""
Write-Host "Starting SmartTap local test application."
Write-Host "Open this URL in a browser: http://127.0.0.1:$Port/"
Write-Host "Press Ctrl+C in this window to stop SmartTap."
Write-Host ""

& $venvPython -m uvicorn smarttap_api:app `
    --host 127.0.0.1 `
    --port $Port `
    --workers 1

exit $LASTEXITCODE
