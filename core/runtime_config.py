from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _path_setting(name: str, default: Path) -> Path:
    raw_value = os.getenv(name, "").strip()
    return Path(raw_value).expanduser() if raw_value else default


def _int_setting(name: str, default: int, *, minimum: int = 0) -> int:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default
    try:
        parsed = int(raw_value)
    except ValueError:
        return default
    return max(parsed, minimum)


def _float_setting(name: str, default: float, *, minimum: float = 0.0) -> float:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default
    try:
        parsed = float(raw_value)
    except ValueError:
        return default
    return max(parsed, minimum)


def _bool_setting(name: str, default: bool = False) -> bool:
    raw_value = os.getenv(name, "").strip().lower()
    if not raw_value:
        return default
    return raw_value in {"1", "true", "yes", "on"}


def _csv_setting(name: str, default: Iterable[str] = ()) -> tuple[str, ...]:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return tuple(default)
    return tuple(value.strip() for value in raw_value.split(",") if value.strip())


DATA_DIR = _path_setting("SMARTTAP_DATA_DIR", PROJECT_ROOT / "data")
OUTPUT_DIR = _path_setting("SMARTTAP_OUTPUT_DIR", Path("outputs"))
CACHE_DIR = _path_setting("SMARTTAP_CACHE_DIR", PROJECT_ROOT / ".cache")
WEB_DIST_DIR = _path_setting("SMARTTAP_WEB_DIST_DIR", PROJECT_ROOT / "web" / "dist")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").strip().rstrip("/")
DEFAULT_MODEL = "gemma3:latest"
SMARTTAP_MODEL = os.getenv("SMARTTAP_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
OLLAMA_TIMEOUT_SECONDS = _float_setting("SMARTTAP_OLLAMA_TIMEOUT_SECONDS", 90.0, minimum=1.0)
OPENET_REQUIRED = _bool_setting("SMARTTAP_OPENET_REQUIRED", False)
SERVE_WEB = _bool_setting("SMARTTAP_SERVE_WEB", False)

AGRIMET_STATIONS_URL = os.getenv(
    "SMARTTAP_AGRIMET_STATIONS_URL",
    "https://www.usbr.gov/pn/agrimet/agrimetmap/usbr_map.json",
).strip()
AGRIMET_DAILY_URL = os.getenv(
    "SMARTTAP_AGRIMET_DAILY_URL",
    "https://www.usbr.gov/pn-bin/daily.pl",
).strip()
AGRIMET_CONNECT_TIMEOUT_SECONDS = _float_setting(
    "SMARTTAP_AGRIMET_CONNECT_TIMEOUT_SECONDS",
    15.0,
    minimum=1.0,
)
AGRIMET_READ_TIMEOUT_SECONDS = _float_setting(
    "SMARTTAP_AGRIMET_READ_TIMEOUT_SECONDS",
    60.0,
    minimum=1.0,
)
AGRIMET_MAX_RETRIES = _int_setting("SMARTTAP_AGRIMET_MAX_RETRIES", 2, minimum=0)

CORS_ORIGINS = _csv_setting(
    "SMARTTAP_CORS_ORIGINS",
    ("http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000", "https://agwater.oregonstate.edu", "https://agwater.org"),
)
LOG_LEVEL = os.getenv("SMARTTAP_LOG_LEVEL", "INFO").strip().upper() or "INFO"
EXPOSE_INTERNAL_FILE_PATHS = _bool_setting("SMARTTAP_EXPOSE_INTERNAL_FILE_PATHS", False)
