[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$VenvPath = "D:\SmartTap\app\.venv-local",
    [string]$EnvironmentFile = "D:\SmartTap\app\smarttap.env"
)

$ErrorActionPreference = "Stop"

function Import-EnvironmentFile {
    param([string]$Path)

    if (-not (Test-Path $Path)) {
        throw "SmartTap environment file not found: $Path"
    }

    foreach ($line in Get-Content $Path) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#")) {
            continue
        }

        $parts = $trimmed.Split("=", 2)
        if ($parts.Count -ne 2) {
            throw "Invalid environment entry in ${Path}: $line"
        }
        [Environment]::SetEnvironmentVariable($parts[0].Trim(), $parts[1].Trim(), "Process")
    }
}

Import-EnvironmentFile -Path $EnvironmentFile

$venvPython = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "SmartTap virtual environment not found: $venvPython"
}

$apiHost = if ($env:SMARTTAP_API_HOST) { $env:SMARTTAP_API_HOST } else { "127.0.0.1" }
$apiPort = if ($env:SMARTTAP_API_PORT) { $env:SMARTTAP_API_PORT } else { "8000" }

Set-Location $ProjectRoot
Write-Host "Starting SmartTap API at http://${apiHost}:${apiPort}"
& $venvPython -m uvicorn smarttap_api:app `
    --host $apiHost `
    --port $apiPort `
    --workers 1

exit $LASTEXITCODE

