# SmartTap

SmartTap turns plain-English questions about Oregon agricultural and weather data into charts, summaries, and inspectable evidence.

The retained product surface is one shared pipeline used by the Streamlit UI and CLI:

`parse -> validate -> fetch -> visualize -> explain`

SmartTap is an evidence system, not a final-answer engine. Its job is to return the right data, chart, and metadata package so the next reviewer can verify what the query actually shows.

## Supported Surface

- Time-series evidence views
- Statistical summaries
- Crop ranking and crop-distribution summaries
- Coordinated OpenET + AgriMet evidence packages
- Deterministic confirmation, clarification, validation, and explanation flows

Data sources:

- OpenET field and crop data from local parquet runtime artifacts
- AgriMet weather data from the live USBR AgriMet API

## Repo Layout

- `core/`, `llm/`, `smarttap_service.py`, `smarttap_ui.py`, `smarttap.py`: runtime code
- `reference/`: tracked small reference assets used by code and handoff docs
- `data/`: local-only heavy datasets and acquisition notes
- `artifacts/qa/`: optional generated workbook QA bundle
- `artifacts/examples/partner_queries/`: optional generated sample evidence runs
- `docs/`: current docs for onboarding, architecture, and handoff
- `docs/archive/`: historical planning and legacy reference docs
- `scripts/`: active utilities
- `scripts/archive/`: legacy utilities kept for reference only
- `tests/`: retained automated test suite

More detail is in [docs/REPO_HANDOFF.md](docs/REPO_HANDOFF.md).

## Quick Start

1. Create a virtual environment and install dependencies.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Make sure Ollama is available for natural-language parsing.

```bash
ollama pull gemma3:latest
ollama serve
```

3. Optionally download the local OpenET data into `data/`.

See [data/README.md](data/README.md).

SmartTap can start without OpenET. AgriMet queries remain available, and an
OpenET query returns a clear message that the local OpenET dataset is not
present.

4. Run the legacy Streamlit UI.

```bash
./run_ui.sh
```

The UI starts at [http://localhost:8501](http://localhost:8501).

## React UI + API

SmartTap now also includes a React frontend backed by a FastAPI service.

Start the API:

```bash
./run_api.sh
```

The API starts at [http://localhost:8000](http://localhost:8000).

Start the React app in a second terminal:

```bash
./run_web.sh
```

The React development app starts at
[http://localhost:5173/](http://localhost:5173/)
and proxies `/api/*` requests to the local FastAPI backend.

Available API routes:

- `GET /api/health`
- `GET /api/ready`
- `POST /api/query`
- `POST /api/followup`
- `POST /api/confirmation/edit`
- `POST /api/confirmation/confirm`

In production, the existing web server publishes those endpoints below the
project-specific prefix:

```text
/smarttap/pilot1/      -> React frontend
/smarttap/pilot1/api/  -> FastAPI /api/
```

The existing website root and its root-level `/api` routes are not changed.

## Local Testing ZIP

The localhost testing package serves the compiled React frontend and FastAPI
from one process:

```text
http://127.0.0.1:8000/       -> React frontend
http://127.0.0.1:8000/api/*  -> FastAPI
```

It does not require IIS, ARR, or OpenET data. On Windows, extract the package
and double-click `START-SMARTTAP-LOCAL.bat`. See
[`deploy/LOCAL-TEST-INSTRUCTIONS.md`](deploy/LOCAL-TEST-INSTRUCTIONS.md).

To rebuild this testing package:

```bash
cd web
VITE_PUBLIC_BASE_PATH=/ npm run build
cd ..
python -m scripts.build_local_test_release
```

## CLI

```bash
python smarttap.py "Show temperature in Corvallis for July 2024"
```

## Data Requirements

Tracked reference assets now live in `reference/`:

- `reference/agrimet_stations_full_metadata.csv`
- `reference/CDL_Crop_Codes_Oregon.csv`
- `reference/openet_variable_keywords.json`
- `reference/crop_name_keywords.json`

Optional local OpenET data lives in `data/`:

- `data/openet/field_index.parquet`
- `data/openet/annual/*.parquet`
- `data/openet/monthly/*/*.parquet`

Optional:

- `data/field_points.gpkg` and `data/preliminary_or_field_geopackage.gpkg` as offline source files for parquet materialization
- `data/openet/field_combined_long.csv` and `data/openet/huc_combined_long.csv` only for legacy explicit non-location field/HUC fetch modes

## OpenET Setup

The current statewide location-query path is parquet-backed.

1. Acquire the source GeoPackages:
   - `data/field_points.gpkg`
   - `data/preliminary_or_field_geopackage.gpkg`
2. Materialize the runtime parquet store:

```bash
python scripts/materialize_openet_parquet.py
```

Runtime OpenET queries then read only from `data/openet/`. The GeoPackages are offline source inputs for materialization and are not used by the active location-query runtime.

Validate a materialized runtime store:

```bash
python scripts/validate_runtime_data.py --openet-dir data/openet
```

Create the production transfer ZIP after building the frontend:

```bash
python scripts/build_release.py
```

The release ZIP excludes runtime datasets, caches, generated outputs, and
`node_modules`. See [deploy/README-SERVER.md](deploy/README-SERVER.md) for the
Windows handoff procedure.

## Production Deployment

Production uses a separate FastAPI/Uvicorn process, a compiled React frontend,
an existing Ollama server, local OpenET Parquet data, and live USBR AgriMet API
access.

Install only production dependencies with:

```bash
pip install -r requirements-prod.txt
```

Runtime paths, Ollama, CORS, timeouts, and logging are configured through
environment variables. The Windows server setup, PowerShell scripts, proxy
templates, readiness checks, and smoke tests are documented in
[deploy/README-SERVER.md](deploy/README-SERVER.md).

## Testing

Run the retained suite with the development dependencies installed:

```bash
python -m pytest -q
```

The lightweight wrapper below runs the same suite:

```bash
python tests/run_tests.py
```

Frontend tests and build:

```bash
cd web
npm test
npm run build
```

Testing/reporting helpers:

```bash
python scripts/run_regression_suite.py --output evaluation_results/regression_suite_latest
python scripts/export_qa_bundle.py --output-dir artifacts/qa --clean
python scripts/evaluate_prompts.py --output evaluation_results/prompt_benchmark_latest --prompt-dir prompts/variants --repeats 3
python scripts/build_testing_report.py --regression-report evaluation_results/regression_suite_latest --qa-run-summary artifacts/qa/run_summary.json --workbook-eval evaluation_results/workbook_evaluation_20260415_071203.json --output evaluation_results/testing_story_latest
```

Notes:

- `scripts/evaluate_prompts.py` benchmarks `prompts/interpretation.txt` and prompt variants against retained, stretch, and adversarial parser fixtures.
- Prompt benchmarking needs a reachable local Ollama server at `OLLAMA_HOST` and the configured model, such as `gemma3:latest`.

## Handoff Docs

- [docs/REPO_HANDOFF.md](docs/REPO_HANDOFF.md)
- [docs/ARCHITECTURE_CONTRACTS.md](docs/ARCHITECTURE_CONTRACTS.md)
- [docs/QUERY_EVIDENCE_OUTPUT_SPEC.md](docs/QUERY_EVIDENCE_OUTPUT_SPEC.md)
- [deploy/README-SERVER.md](deploy/README-SERVER.md)
