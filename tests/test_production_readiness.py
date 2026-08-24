from __future__ import annotations

import json
import zipfile
from pathlib import Path

import httpx
import pandas as pd
from fastapi.testclient import TestClient

import core.agrimet_api as agrimet_api
import core.readiness as readiness
import smarttap_api as smarttap_api_module
from scripts.data_manifest import create_manifest, verify_manifest
from scripts.build_local_test_release import build_local_test_release
from scripts.build_release import build_release
from scripts.validate_runtime_data import REQUIRED_MONTHLY_VARIABLES, validate_openet_data
from core.openet_store import (
    OPENET_DATASET_MISSING_MESSAGE,
    OpenETParquetStore,
)
from smarttap_service import _base_name


client = TestClient(smarttap_api_module.app)


def test_ollama_model_readiness_is_case_insensitive():
    assert readiness._model_is_available(
        "gemma3:latest",
        ["Gemma3:latest", "Llama3.1:latest"],
    )


def test_base_names_are_unique_and_include_subsecond_precision():
    first = _base_name()
    second = _base_name()

    assert first.startswith("chart_")
    assert second.startswith("chart_")
    assert first != second
    assert len(first.rsplit("_", 1)[-1]) == 8


def test_readiness_endpoint_uses_503_for_missing_dependencies(monkeypatch):
    monkeypatch.setattr(
        smarttap_api_module,
        "check_runtime_readiness",
        lambda: {
            "status": "not_ready",
            "app": "smarttap-api",
            "checks": {
                "openet": {
                    "status": "error",
                    "field_index": "D:\\SmartTap\\data\\openet\\field_index.parquet",
                }
            },
        },
    )

    response = client.get("/api/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert "field_index" not in response.json()["checks"]["openet"]
    assert response.headers["X-Request-ID"]


def test_readiness_endpoint_returns_200_when_dependencies_are_ready(monkeypatch):
    monkeypatch.setattr(
        smarttap_api_module,
        "check_runtime_readiness",
        lambda: {
            "status": "ready",
            "app": "smarttap-api",
            "checks": {"openet": {"status": "ok"}},
        },
    )

    response = client.get("/api/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_missing_openet_is_optional_for_local_testing(tmp_path, monkeypatch):
    monkeypatch.setattr(readiness, "OPENET_REQUIRED", False)
    monkeypatch.setattr(
        readiness,
        "OPENET_FIELD_INDEX_PARQUET",
        tmp_path / "openet" / "field_index.parquet",
    )
    monkeypatch.setattr(readiness, "OPENET_ANNUAL_DIR", tmp_path / "openet" / "annual")
    monkeypatch.setattr(readiness, "OPENET_MONTHLY_DIR", tmp_path / "openet" / "monthly")

    report = readiness._openet_check()

    assert report["status"] == "unavailable"
    assert report["required"] is False
    assert report["available"] is False
    assert report["detail"] == OPENET_DATASET_MISSING_MESSAGE


def test_missing_openet_store_returns_clear_local_message(tmp_path):
    store = OpenETParquetStore(tmp_path)

    try:
        store.field_index()
    except FileNotFoundError as exc:
        assert str(exc) == OPENET_DATASET_MISSING_MESSAGE
    else:
        raise AssertionError("Missing OpenET data should raise FileNotFoundError.")


def test_agrimet_request_retries_transient_server_errors(monkeypatch):
    attempts = 0

    def fake_get(url, *, params, timeout):
        nonlocal attempts
        del params, timeout
        attempts += 1
        request = httpx.Request("GET", url)
        if attempts == 1:
            return httpx.Response(503, request=request)
        return httpx.Response(200, request=request, json={"features": []})

    monkeypatch.setattr(agrimet_api.httpx, "get", fake_get)
    monkeypatch.setattr(agrimet_api.time, "sleep", lambda _: None)
    monkeypatch.setattr(agrimet_api, "AGRIMET_MAX_RETRIES", 1)

    response = agrimet_api._get_with_retries("https://example.invalid/stations")

    assert response.status_code == 200
    assert attempts == 2


def test_missing_precipitation_sensor_remains_missing(monkeypatch):
    monkeypatch.setattr(
        agrimet_api,
        "find_station_by_name",
        lambda _: {
            "properties": {
                "siteid": "demo",
                "title": "Demo Station",
                "state": "OR",
            },
            "geometry": {"coordinates": [-123.0, 44.0]},
        },
    )
    monkeypatch.setattr(
        agrimet_api,
        "get_data_from_station",
        lambda **_: "DateTime,demo_mx,demo_mn\n2024-01-01,60,40\n2024-01-02,61,41\n",
    )

    result = agrimet_api.fetch_agrimet_api_data(
        "Demo",
        ["PC"],
        "2024-01-01",
        "2024-01-02",
    )

    assert result["daily_precip_in"].isna().all()
    assert result["cum_precip_in"].isna().all()


def test_available_precipitation_is_accumulated(monkeypatch):
    monkeypatch.setattr(
        agrimet_api,
        "find_station_by_name",
        lambda _: {
            "properties": {
                "siteid": "demo",
                "title": "Demo Station",
                "state": "OR",
            },
            "geometry": {"coordinates": [-123.0, 44.0]},
        },
    )
    monkeypatch.setattr(
        agrimet_api,
        "get_data_from_station",
        lambda **_: "DateTime,demo_pp\n2024-01-01,0.2\n2024-01-02,0.3\n",
    )

    result = agrimet_api.fetch_agrimet_api_data(
        "Demo",
        ["PC"],
        "2024-01-01",
        "2024-01-02",
    )

    assert result["daily_precip_in"].tolist() == [0.2, 0.3]
    assert result["cum_precip_in"].tolist() == [0.2, 0.5]


def _write_parquet(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)


def test_runtime_data_validator_accepts_complete_minimal_tree(tmp_path):
    openet_dir = tmp_path / "openet"
    _write_parquet(
        openet_dir / "field_index.parquet",
        pd.DataFrame(
            [
                {
                    "OPENET_ID": "1",
                    "County": "Benton",
                    "Nearest_City_1": "Corvallis",
                    "Latitude": 44.56,
                    "Longitude": -123.26,
                }
            ]
        ),
    )
    _write_parquet(
        openet_dir / "annual" / "2023.parquet",
        pd.DataFrame([{"OPENET_ID": "1", "year": 2023, "crop_code": 1}]),
    )
    for variable in REQUIRED_MONTHLY_VARIABLES:
        _write_parquet(
            openet_dir / "monthly" / variable / "2023.parquet",
            pd.DataFrame(
                [
                    {
                        "OPENET_ID": "1",
                        "datetime": pd.Timestamp("2023-01-01"),
                        "value": 1.0,
                    }
                ]
            ),
        )

    report = validate_openet_data(openet_dir)

    assert report["status"] == "ok"
    assert report["annual_file_count"] == 1
    assert report["missing_monthly_variables"] == []


def test_data_manifest_detects_changed_files(tmp_path):
    data_dir = tmp_path / "openet"
    data_dir.mkdir()
    data_file = data_dir / "example.txt"
    data_file.write_text("original", encoding="utf-8")
    manifest = tmp_path / "manifest.txt"

    assert create_manifest(data_dir, manifest) == 0
    assert verify_manifest(data_dir, manifest) == 0

    data_file.write_text("changed", encoding="utf-8")
    assert verify_manifest(data_dir, manifest) == 1


def test_release_builder_excludes_runtime_data_and_writes_checksum(tmp_path):
    project_root = tmp_path / "project"
    output_path = project_root / "dist" / "smarttap-release.zip"
    required_files = {
        "requirements-prod.txt": "fastapi==1.0\n",
        "deploy/start-api.ps1": "Write-Host 'start'\n",
        "web/dist/index.html": (
            '<script src="/smarttap/pilot1/assets/app.js"></script>\n'
        ),
        "deploy/start-smarttap.bat": "@echo off\n",
        "deploy/SERVER-INSTALL-STEPS.md": "# Install\n",
        "core/app.py": "APP = 'smarttap'\n",
        "data/openet/private.parquet": "runtime data\n",
        "outputs/result.csv": "generated output\n",
    }
    for relative_path, content in required_files.items():
        path = project_root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    report = build_release(output_path, project_root=project_root)

    assert report["git_revision"] is None
    assert report["git_dirty"] is None
    assert report["public_path"] == "/smarttap/pilot1/"
    assert Path(str(report["checksum_file"])).is_file()
    with zipfile.ZipFile(output_path) as archive:
        names = set(archive.namelist())
        assert "core/app.py" in names
        assert "web/dist/index.html" in names
        assert "release-manifest.json" in names
        assert "data/openet/private.parquet" not in names
        assert "outputs/result.csv" not in names


def test_local_release_builder_packages_root_frontend_without_openet(tmp_path):
    project_root = tmp_path / "project"
    output_path = project_root / "dist" / "smarttap-local-test.zip"
    required_files = {
        "requirements-prod.txt": "fastapi==1.0\n",
        "START-SMARTTAP-LOCAL.bat": "@echo off\n",
        "deploy/setup-local-test.ps1": "Write-Host 'setup'\n",
        "deploy/start-local-test.ps1": "Write-Host 'start'\n",
        "deploy/LOCAL-TEST-INSTRUCTIONS.md": "# Local test\n",
        "web/dist/index.html": '<script src="/assets/app.js"></script>\n',
        "core/app.py": "APP = 'smarttap'\n",
        "data/openet/private.parquet": "runtime data\n",
    }
    for relative_path, content in required_files.items():
        path = project_root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    report = build_local_test_release(output_path, project_root=project_root)

    assert report["public_url"] == "http://127.0.0.1:8000/"
    assert report["openet_required"] is False
    with zipfile.ZipFile(output_path) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("release-manifest.json"))
        assert "START-SMARTTAP-LOCAL.bat" in names
        assert "web/dist/index.html" in names
        assert "data/openet/private.parquet" not in names
        assert manifest["release_kind"] == "localhost-test"
        assert manifest["public_path"] == "/"
        assert manifest["openet_required"] is False


def test_unexpected_api_errors_have_a_request_id(monkeypatch):
    def fail_process_query(*args, **kwargs):
        del args, kwargs
        raise RuntimeError("sensitive internal error")

    monkeypatch.setattr(smarttap_api_module, "process_query", fail_process_query)
    non_raising_client = TestClient(smarttap_api_module.app, raise_server_exceptions=False)

    response = non_raising_client.post("/api/query", json={"query": "test"})

    assert response.status_code == 500
    payload = response.json()
    assert payload["detail"] == "SmartTap encountered an unexpected server error."
    assert payload["request_id"]
    assert response.headers["X-Request-ID"] == payload["request_id"]
    assert "sensitive internal error" not in json.dumps(payload)
