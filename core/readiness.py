from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import httpx
import pyarrow.parquet as pq

from .openet_store import OPENET_DATASET_MISSING_MESSAGE
from .paths import (
    MATPLOTLIB_CACHE_DIR,
    OPENET_ANNUAL_DIR,
    OPENET_FIELD_INDEX_PARQUET,
    OPENET_MONTHLY_DIR,
)
from .runtime_config import (
    AGRIMET_DAILY_URL,
    AGRIMET_STATIONS_URL,
    OLLAMA_HOST,
    OLLAMA_TIMEOUT_SECONDS,
    OPENET_REQUIRED,
    OUTPUT_DIR,
    SMARTTAP_MODEL,
)


def _writable_directory_check(path: Path) -> dict[str, Any]:
    try:
        path.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix=".smarttap-ready-", dir=path, delete=True):
            pass
        return {"status": "ok", "path": str(path), "writable": True}
    except OSError as exc:
        return {
            "status": "error",
            "path": str(path),
            "writable": False,
            "detail": str(exc),
        }


def _model_is_available(configured_model: str, installed_models: list[str]) -> bool:
    normalized_configured = configured_model.casefold()
    normalized_installed = [model.casefold() for model in installed_models]
    if normalized_configured in normalized_installed:
        return True
    if ":" not in normalized_configured:
        return any(
            model.split(":", 1)[0] == normalized_configured
            for model in normalized_installed
        )
    return False


def _ollama_check() -> dict[str, Any]:
    try:
        response = httpx.get(
            f"{OLLAMA_HOST}/api/tags",
            timeout=min(OLLAMA_TIMEOUT_SECONDS, 10.0),
        )
        response.raise_for_status()
        payload = response.json()
        installed_models = sorted(
            {
                str(model.get("name") or model.get("model") or "")
                for model in payload.get("models", [])
                if isinstance(model, dict) and (model.get("name") or model.get("model"))
            }
        )
        model_available = _model_is_available(SMARTTAP_MODEL, installed_models)
        return {
            "status": "ok" if model_available else "error",
            "host": OLLAMA_HOST,
            "configured_model": SMARTTAP_MODEL,
            "model_available": model_available,
            "installed_models": installed_models,
            "detail": None if model_available else "The configured SmartTap model is not installed in Ollama.",
        }
    except (httpx.HTTPError, ImportError, ValueError) as exc:
        return {
            "status": "error",
            "host": OLLAMA_HOST,
            "configured_model": SMARTTAP_MODEL,
            "model_available": False,
            "installed_models": [],
            "detail": str(exc),
        }


def _openet_check() -> dict[str, Any]:
    field_index_exists = OPENET_FIELD_INDEX_PARQUET.is_file()
    annual_files = sorted(OPENET_ANNUAL_DIR.glob("*.parquet")) if OPENET_ANNUAL_DIR.is_dir() else []
    monthly_directories = (
        sorted(path for path in OPENET_MONTHLY_DIR.iterdir() if path.is_dir())
        if OPENET_MONTHLY_DIR.is_dir()
        else []
    )
    required_columns_present = False
    diagnostic_detail: str | None = None

    if field_index_exists:
        try:
            schema_names = set(pq.ParquetFile(OPENET_FIELD_INDEX_PARQUET).schema.names)
            required_columns_present = "OPENET_ID" in schema_names
            if not required_columns_present:
                diagnostic_detail = "field_index.parquet is missing the OPENET_ID column."
        except (OSError, ValueError) as exc:
            diagnostic_detail = f"field_index.parquet could not be read: {exc}"
    else:
        diagnostic_detail = "field_index.parquet is missing."

    ok = (
        field_index_exists
        and required_columns_present
        and bool(annual_files)
        and bool(monthly_directories)
    )
    if not annual_files:
        diagnostic_detail = diagnostic_detail or "No annual OpenET Parquet files were found."
    if not monthly_directories:
        diagnostic_detail = diagnostic_detail or "No monthly OpenET variable directories were found."

    return {
        "status": "ok" if ok else ("error" if OPENET_REQUIRED else "unavailable"),
        "required": OPENET_REQUIRED,
        "available": ok,
        "field_index": str(OPENET_FIELD_INDEX_PARQUET),
        "field_index_exists": field_index_exists,
        "required_columns_present": required_columns_present,
        "annual_file_count": len(annual_files),
        "monthly_variable_count": len(monthly_directories),
        "detail": None if ok else OPENET_DATASET_MISSING_MESSAGE,
        "diagnostic_detail": diagnostic_detail,
    }


def check_runtime_readiness() -> dict[str, Any]:
    checks = {
        "ollama": _ollama_check(),
        "openet": _openet_check(),
        "outputs": _writable_directory_check(OUTPUT_DIR),
        "cache": _writable_directory_check(MATPLOTLIB_CACHE_DIR),
        "agrimet": {
            "status": "configured",
            "station_url": AGRIMET_STATIONS_URL,
            "daily_url": AGRIMET_DAILY_URL,
            "detail": "Outbound AgriMet connectivity is verified by the deployment smoke test.",
        },
    }
    required_checks = {"ollama", "outputs", "cache"}
    if OPENET_REQUIRED:
        required_checks.add("openet")
    ready = all(checks[name].get("status") == "ok" for name in required_checks)
    return {
        "status": "ready" if ready else "not_ready",
        "app": "smarttap-api",
        "checks": checks,
    }
