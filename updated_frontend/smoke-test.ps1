[CmdletBinding()]
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"

function Invoke-JsonPost {
    param(
        [string]$Path,
        [hashtable]$Body
    )

    return Invoke-RestMethod `
        -Uri "$BaseUrl$Path" `
        -Method Post `
        -ContentType "application/json" `
        -Body ($Body | ConvertTo-Json -Depth 30)
}

function Invoke-ConfirmedQuery {
    param(
        [string]$Query,
        [hashtable]$Spec
    )

    $initial = Invoke-JsonPost -Path "/api/query" -Body @{
        query = $Query
        spec = $Spec
    }
    if (-not $initial.needs_confirmation) {
        throw "Expected confirmation for '$Query', but SmartTap returned a different state."
    }

    $final = Invoke-JsonPost -Path "/api/confirmation/confirm" -Body @{
        pending_spec = $initial.spec
        original_query = $Query
    }
    if (-not $final.success) {
        throw "Confirmed query failed: $($final.error)"
    }
    return $final
}

Write-Host "1/5 Checking API liveness"
$health = Invoke-RestMethod -Uri "$BaseUrl/api/health"
if ($health.status -ne "ok") {
    throw "SmartTap liveness check failed."
}

Write-Host "2/5 Checking runtime readiness"
$ready = Invoke-RestMethod -Uri "$BaseUrl/api/ready"
if ($ready.status -ne "ready") {
    throw "SmartTap readiness check failed."
}

Write-Host "3/5 Checking Ollama interpretation"
$interpretation = Invoke-JsonPost -Path "/api/query" -Body @{
    query = "Show temperature in Corvallis from July 1 through July 3, 2024."
}
if (-not ($interpretation.needs_confirmation -or $interpretation.needs_clarification)) {
    throw "Ollama interpretation did not return a confirmation or clarification state."
}

Write-Host "4/5 Checking an AgriMet execution"
$agrimet = Invoke-ConfirmedQuery `
    -Query "Show temperature in Corvallis from July 1 through July 3, 2024." `
    -Spec @{
        task = "visualize_timeseries"
        dataset = "agrimet"
        location = "corvallis"
        display_location = "Corvallis"
        location_type = "city"
        variables = @("OBM")
        start_date = "2024-07-01"
        end_date = "2024-07-03"
        interval = "daily"
        chart_type = "line"
    }

Write-Host "5/5 Checking an OpenET execution"
$openet = Invoke-ConfirmedQuery `
    -Query "Show monthly ETa in Corvallis during 2021." `
    -Spec @{
        task = "visualize_timeseries"
        dataset = "openet"
        location = "corvallis"
        display_location = "Corvallis"
        location_type = "city"
        variables = @("ETa")
        start_date = "2021-01-01"
        end_date = "2021-12-31"
        interval = "monthly"
        chart_type = "line"
    }

Write-Host "SmartTap smoke tests passed."
Write-Host "AgriMet status: $($agrimet.summary.status)"
Write-Host "OpenET status: $($openet.summary.status)"

