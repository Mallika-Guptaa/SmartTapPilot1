# SmartTap Windows Server Handoff

SmartTap is deployed as a separate FastAPI service. It does not modify or import
the existing AgWater Flask/APIFlask application. Both applications may use the
same Ollama process at `127.0.0.1:11434`.

SmartTap Pilot 1 uses the existing public website and is mounted only below:

```text
/smarttap/pilot1/
```

The existing website root, its `/api` routes, and future paths such as
`/smarttap/pilot2/` remain separate.

## Expected layout

```text
D:\SmartTap\
├── app\
├── data\
│   └── openet\
├── outputs\
├── cache\
├── logs\
├── venv\
└── smarttap.env
```

The service account needs read access to `app` and `data`, plus write access to
`outputs`, `cache`, and the service log destination.

## Server values required

Copy `deploy\smarttap.env.template` to `D:\SmartTap\smarttap.env` and fill:

- the approved Windows service account.

The confirmed server values are already populated:

```text
SMARTTAP_MODEL=gemma3:latest
SMARTTAP_CORS_ORIGINS=https://agwater.oregonstate.edu
SMARTTAP_PUBLIC_PATH=/smarttap/pilot1
SMARTTAP_PUBLIC_URL=https://agwater.oregonstate.edu/smarttap/pilot1/
SMARTTAP_SERVICE_METHOD=TASK_SCHEDULER_BAT
```

Model-name readiness checks are case-insensitive because Ollama may display
`Gemma3:latest` but normalize API responses to `gemma3:latest`.

Do not commit or redistribute the completed environment file.

## Data preparation

Copy the normalized OpenET Parquet tree to `D:\SmartTap\data\openet`. The raw
GeoPackages are not required at runtime when the Parquet files have already been
materialized.

Validate the data:

```powershell
D:\SmartTap\.venv-local\Scripts\python.exe `
    D:\SmartTap\scripts\validate_runtime_data.py `
    --openet-dir D:\SmartTap\data\source\openet
```

Verify a supplied checksum manifest:

```powershell
D:\SmartTap\.venv-local\Scripts\python.exe `
    D:\SmartTap\scripts\data_manifest.py verify `
    --data-dir D:\SmartTap\data\source\openet `
    --manifest D:\SmartTap\openet-sha256.txt
```

Both commands must exit with code `0`.

## Install

The recommended transfer artifact is produced on the build machine after the
frontend build:

```powershell
python scripts\build_release.py
```

Transfer `dist\smarttap-release.zip` and
`dist\smarttap-release.zip.sha256`. Verify the external checksum using the
organization's approved process, then extract the ZIP into
`D:\SmartTap\app`. The ZIP contains a `release-manifest.json` with per-file
SHA-256 hashes and the source Git state. It deliberately excludes the OpenET
and optional AgriMet data directories.

Run PowerShell from the application directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\deploy\setup.ps1 `
    -ProjectRoot D:\SmartTap\app `
    -VenvPath D:\SmartTap\venv
```

The release already contains the production frontend in `web\dist`; Node.js is
not required on the server. Use `-BuildWeb` only when intentionally rebuilding
the frontend from source.

## Run interactively

Use this only for initial verification:

```powershell
.\deploy\start-api.ps1 `
    -ProjectRoot D:\SmartTap\app `
    -VenvPath D:\SmartTap\venv `
    -EnvironmentFile D:\SmartTap\smarttap.env
```

The production command intentionally uses one worker and does not use reload.

## Smoke test

With the API running:

```powershell
.\deploy\smoke-test.ps1 -BaseUrl http://127.0.0.1:8000
```

The script checks liveness, dependency readiness, Ollama interpretation, a live
AgriMet query, and a local OpenET query.

## Reverse proxy

Do not replace the existing site's document root. Add only these scoped routes:

```text
/smarttap/pilot1/      -> D:\SmartTap\app\web\dist
/smarttap/pilot1/api/  -> http://127.0.0.1:8000/api/
```

Keep FastAPI bound to `127.0.0.1:8000`; it continues to expose its internal
routes as `/api/*`. The public reverse proxy removes `/smarttap/pilot1` before
forwarding the API request.

The current server report says no reverse proxy is in use. A public route cannot
reach the localhost FastAPI process without a routing mechanism. Before this
step, the server administrator must identify what currently owns
`agwater.oregonstate.edu` on ports 80 and 443 and use its supported path-routing
method. IIS/ARR and Nginx examples are supplied, but neither should be installed
or assumed without the administrator's approval.

### IIS

Under the existing IIS site, create an IIS Application with the alias:

```text
smarttap/pilot1
```

Set its physical path to:

```text
D:\SmartTap\app\web\dist
```

Copy `deploy\iis-web.config.example` to
`D:\SmartTap\app\web\dist\web.config`. IIS URL Rewrite and Application Request
Routing proxy support must be enabled. Do not modify the existing root
application's routes.

### Nginx

Merge the locations from `deploy\nginx-smarttap.conf.template` into the existing
HTTPS `server` block. Replace only
`<ABSOLUTE_PATH_TO_SMARTTAP_WEB_DIST>`. Do not add another `server_name` or
replace the existing `location /`.

TLS, DNS, authentication, rate limiting, and the final public hostname remain
server-administrator responsibilities.

Because SmartTap uses the existing `agwater.oregonstate.edu` hostname, no new
DNS name is required. The existing certificate can cover the new paths, subject
to the server administrator's normal HTTPS configuration.

After configuring the reverse proxy, verify the public route:

```powershell
curl.exe -i https://<EXISTING_PUBLIC_HOSTNAME>/smarttap/pilot1/api/health
.\deploy\smoke-test.ps1 `
    -BaseUrl https://<EXISTING_PUBLIC_HOSTNAME>/smarttap/pilot1
```

The browser application must be opened with the trailing slash:

```text
https://<EXISTING_PUBLIC_HOSTNAME>/smarttap/pilot1/
```

## Service installation

Use `deploy\start-smarttap.bat` with Windows Task Scheduler, matching the
server's established process:

1. create a task named `SmartTap Pilot 1 API`;
2. select **Run whether user is logged on or not**;
3. use the approved unprivileged service account;
4. trigger **At startup**, with a short delay if Ollama needs time to start;
5. run `D:\SmartTap\app\deploy\start-smarttap.bat`;
6. set **Start in** to `D:\SmartTap\app`;
7. enable restart on failure and do not start a second instance;
8. capture output in `D:\SmartTap\logs\smarttap-api.log`.

The scheduled task must:

- start after Ollama;
- run as the approved unprivileged service account;
- restart after failure and server reboot;
- use `D:\SmartTap\smarttap.env`;
- capture stdout and stderr in the approved log destination.

## Rollback

Keep the previous application release in a separate directory. To roll back:

1. stop the SmartTap service;
2. point the service working directory to the previous release;
3. retain the same environment and data directories;
4. start the service;
5. run `deploy\smoke-test.ps1`.

OpenET data and generated outputs are intentionally stored outside the release
directory, so application rollback does not require copying the datasets.
