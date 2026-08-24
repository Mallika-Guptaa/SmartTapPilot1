# AgriMet API Integration Guide

SmartTap fetches AgriMet weather observations from the USBR API at runtime.
There is no API/local mode switch: active application queries always use the
API. Local AgriMet CSV files are retained only for offline QA and legacy helper
utilities.

## Runtime flow

1. SmartTap interprets a city or station location.
2. `core/location_resolver.py` resolves station candidates from USBR metadata.
3. `core/data_fetcher.py` chooses the best candidate for the requested dates.
4. `core/agrimet_api.py` requests the required daily sensor values.
5. The normal validation, charting, and evidence-output pipeline processes the
   returned records.

The API client uses bounded connect/read timeouts and retries temporary network
errors, HTTP 429 responses, and HTTP 5xx responses.

## Configuration

The production defaults are:

```text
SMARTTAP_AGRIMET_STATIONS_URL=https://www.usbr.gov/pn/agrimet/agrimetmap/usbr_map.json
SMARTTAP_AGRIMET_DAILY_URL=https://www.usbr.gov/pn-bin/daily.pl
SMARTTAP_AGRIMET_CONNECT_TIMEOUT_SECONDS=10
SMARTTAP_AGRIMET_READ_TIMEOUT_SECONDS=45
SMARTTAP_AGRIMET_MAX_RETRIES=2
```

Override these only when the server administrator has approved a different
endpoint, timeout, or retry policy. `deploy/smarttap.env.template` documents the
same settings.

## Required network access

The SmartTap service account must be allowed to make outbound HTTPS requests to
`www.usbr.gov`. Verify the station endpoint from the server:

```powershell
curl.exe -i `
    "https://www.usbr.gov/pn/agrimet/agrimetmap/usbr_map.json"
```

The expected result is HTTP 200 and a JSON response containing a `features`
array.

## Discover stations

Use the station-listing utility from an environment with outbound USBR access:

```powershell
python scripts\list_stations.py --state OR
python scripts\list_stations.py --search Corvallis
python scripts\list_stations.py
```

Station identifiers are typically four-letter codes such as `crvo` for
Corvallis. Exact station availability and sensor coverage come from USBR and can
change over time.

## Supported SmartTap variables

Common mappings include:

| SmartTap variable | AgriMet sensor | Meaning |
|---|---|---|
| `OBM` / `AVG_TMP` | `mx`, `mn` | Average temperature calculated from max/min |
| `MX` | `mx` | Maximum temperature |
| `MN` | `mn` | Minimum temperature |
| `PC` / `24_HR_PCP` | `pp` | Daily precipitation |
| `SR` | `sr` | Solar radiation |
| `WS` / `AV_WSPD` | `ws` | Wind speed |
| `TU` / `RH` / `AVG_HUM` | `rh` | Relative humidity |
| `ET` / `PEN_ET` | `et` | Evapotranspiration |
| `KC` | `kc` | Crop coefficient, if supplied by the station |

Not every station reports every sensor. Missing sensor values remain missing;
SmartTap does not convert missing precipitation observations to zero.

## Application test

After starting the API, the server handoff smoke test checks one live AgriMet
execution:

```powershell
.\deploy\smoke-test.ps1 -BaseUrl http://127.0.0.1:8000
```

For an interactive CLI check:

```powershell
python smarttap.py `
    "Show temperature in Corvallis from July 1 through July 3, 2024."
```

## Troubleshooting

### No station is resolved

- Check the spelling or use the four-letter station ID.
- Run `scripts/list_stations.py --search <name>`.
- Check that the requested dates are within the candidate station's operating
  period.
- Confirm that the local OpenET field index is installed. City-centroid fallback
  resolution uses that index for locations that do not directly match a station.

### No usable values are returned

- Confirm that the station reports the requested sensor.
- Test a known historical date range.
- Check SmartTap logs for the USBR status code and request ID.
- Try another nearby station.

### Request fails or times out

- Confirm outbound TCP 443 access to `www.usbr.gov`.
- Run the station-endpoint `curl.exe` check above.
- Confirm the proxy or firewall is not replacing the JSON response.
- Review the configured timeouts and retry count.

See [README.md](../README.md) and
[deploy/README-SERVER.md](../deploy/README-SERVER.md) for the full deployment
workflow.
