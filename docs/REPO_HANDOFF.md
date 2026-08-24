# Repo Handoff

This file explains what belongs in GitHub, what stays local, and where to look first when taking over SmartTap.

The Pilot 1 production frontend is built for the public sub-route
`/smarttap/pilot1/`. Its public API is `/smarttap/pilot1/api/`; the reverse
proxy forwards that path to FastAPI's internal `/api/` routes.

## Source of Truth

GitHub is the source of truth for:

- runtime code
- current docs
- tests
- small static reference assets in `reference/`
- tracked handoff artifacts in `artifacts/`

Teams or other shared storage should only be used for files that are too large or unsuitable for git.

## Directory Guide

- `core/`, `llm/`, `smarttap_service.py`, `smarttap_ui.py`, `smarttap.py`
  - active runtime surface
- `reference/`
  - tracked small CSV/JSON/HTML/DOCX assets used by code and handoff docs
- `data/`
  - local-only heavy datasets and acquisition notes
- `artifacts/qa/`
  - tracked workbook QA export bundle
- `artifacts/examples/partner_queries/`
  - tracked example evidence runs
- `docs/`
  - current docs
- `docs/archive/`
  - historical or legacy docs retained for reference
- `scripts/`
  - active utilities
- `scripts/archive/`
  - legacy utilities outside the active runtime path
- `outputs/`
  - ignored local runtime outputs

## Required Local Data

See [data/README.md](../data/README.md) for setup details.

At minimum, a full OpenET-enabled local run expects:

- `data/openet/field_index.parquet`
- `data/openet/annual/*.parquet`
- `data/openet/monthly/<variable>/*.parquet`

Raw GeoPackages are offline materialization inputs rather than active runtime
dependencies. AgriMet application queries use the live USBR API; local AgriMet
CSV files are optional QA inputs.

Before deployment, validate the OpenET tree with:

```bash
python scripts/validate_runtime_data.py --openet-dir data/openet
```

## Reference Assets

These are now tracked under `reference/`:

- `agrimet_stations_full_metadata.csv`
- `CDL_Crop_Codes_Oregon.csv`
- `openet_variable_keywords.json`
- `crop_name_keywords.json`

OpenET reference docs are also kept there when they are small enough to live in git.

## Artifacts

### Tracked artifacts

- `artifacts/qa/`: canonical workbook QA bundle
- `artifacts/examples/partner_queries/`: canonical example evidence runs

### Ignored runtime artifacts

- `outputs/charts/`
- `outputs/validation/`
- `outputs/partner_queries/`

Ad hoc runs should never write directly into tracked `artifacts/`.

## Tests

Primary command:

```bash
python -m pytest tests -q
```

Wrapper:

```bash
python tests/run_tests.py
```
