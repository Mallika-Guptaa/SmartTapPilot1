# SmartTap Pilot 1: Server Installation Checklist

These steps deploy SmartTap below the existing AgWater website:

```text
Frontend: https://agwater.oregonstate.edu/smarttap/pilot1/
API:      https://agwater.oregonstate.edu/smarttap/pilot1/api/
Internal: http://127.0.0.1:8000/api/
```

The existing website, root `/api` paths, AgWater Flask environment, ChromaDB,
PostgreSQL, and Ollama installation must remain unchanged.

## 1. Verify and extract the release

Place the ZIP and `.sha256` file in `D:\SmartTap\incoming`. In PowerShell:

```powershell
Set-Location D:\SmartTap\incoming
$expected = ((Get-Content .\smarttap-release.zip.sha256).Trim() -split "\s+")[0]
$actual = (Get-FileHash .\smarttap-release.zip -Algorithm SHA256).Hash
if ($actual -ine $expected) { throw "SmartTap ZIP checksum mismatch." }

New-Item -ItemType Directory -Force D:\SmartTap\app
Expand-Archive `
    -LiteralPath .\smarttap-release.zip `
    -DestinationPath D:\SmartTap\app `
    -Force
```

For an upgrade, stop the old task and preserve the previous application
directory instead of overwriting it.

## 2. Create runtime directories

```powershell
$directories = @(
    "D:\SmartTap\app\data\source\openet",
    "D:\SmartTap\app\outputs",
    "D:\SmartTap\app\cache",
    "D:\SmartTap\app\logs"
)
New-Item -ItemType Directory -Force -Path $directories
```

Copy the normalized OpenET Parquet tree to `D:\SmartTap\app\data\source\openet`.

## 3. Create the server environment file

```powershell
Copy-Item `
    D:\SmartTap\app\deploy\smarttap.env.template `
    D:\SmartTap\app\smarttap.env
notepad D:\SmartTap\smarttap.env
```

Fill only `SMARTTAP_SERVICE_ACCOUNT`. The confirmed model, origin, public
sub-route, Task Scheduler method, storage paths, and port are already present.

## 4. Install SmartTap in its own virtual environment

```powershell
Set-Location D:\SmartTap\app
Set-ExecutionPolicy -Scope Process Bypass
.\deploy\setup.ps1 `
    -ProjectRoot D:\SmartTap\app `
    -VenvPath D:\SmartTap\app\.venv-local
```

Do not install packages into the existing AgWater environment. The compiled
React frontend is already in `web\dist`, so `-BuildWeb` is not required.

## 5. Validate OpenET

```powershell
D:\SmartTap\app\.venv-local\Scripts\python.exe `
    D:\SmartTap\app\scripts\validate_runtime_data.py `
    --openet-dir D:\SmartTap\app\data\source\openet
```

Continue only when the result has `"status": "ok"`.

## 6. Start and test FastAPI locally

```powershell
Set-Location D:\SmartTap\app
.\deploy\start-api.ps1 `
    -ProjectRoot D:\SmartTap\app `
    -VenvPath D:\SmartTap\app\.venv-local `
    -EnvironmentFile D:\SmartTap\app\smarttap.env
```

In a second PowerShell window:

```powershell
curl.exe -i http://127.0.0.1:8000/api/health
curl.exe -i http://127.0.0.1:8000/api/ready
.\deploy\smoke-test.ps1 -BaseUrl http://127.0.0.1:8000
```

Both endpoints must return HTTP 200 and the smoke test must pass.

## 7. Configure Task Scheduler

Create `SmartTap Pilot 1 API` using:

```text
Program:  D:\SmartTap\app\deploy\START-SMARTTAP-TASK.bat
Start in: D:\SmartTap\app
Trigger:  At system startup
Account:  Approved SmartTap service account
```

Select **Run whether user is logged on or not**, add a startup delay if needed
for Ollama, restart after failure, and prevent simultaneous duplicate instances.
Verify `D:\SmartTap\app\logs\smarttap-api.log` is created.

## 8. Configure the two public paths

The server report says no reverse proxy is currently installed. First identify
what owns the existing HTTPS site and choose its approved routing mechanism.
The required mapping is:

```text
/smarttap/pilot1/      -> D:\SmartTap\app\web\dist
/smarttap/pilot1/api/  -> http://127.0.0.1:8000/api/
```

Keep port 8000 localhost-only. Do not change the existing `/`, `/api`, or other
tool routes.

- For IIS, create an Application at `smarttap/pilot1`, point it to `web\dist`,
  enable URL Rewrite/ARR, and copy `iis-web.config.example` as `web.config`.
- For Nginx, merge `nginx-smarttap.conf.template` into the existing HTTPS
  server block.
- If neither is used, implement the same two mappings in the existing web host.

The API mapping is mandatory; serving only the React files is not sufficient.

## 9. Test the public route

```powershell
curl.exe -i `
    https://agwater.oregonstate.edu/apps/smarttap/pilot1/api/health

.\deploy\smoke-test.ps1 `
    -BaseUrl https://agwater.oregonstate.edu/apps/smarttap/pilot1
```

Open this exact URL, including the trailing slash:

```text
https://agwater.oregonstate.edu/apps/smarttap/pilot1/
```

Verify a live AgriMet query, a local OpenET query, charts, explanations, and CSV
download. Finally, restart the scheduled task and verify health/readiness again.
