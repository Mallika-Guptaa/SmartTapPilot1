#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq


REQUIRED_FIELD_INDEX_COLUMNS = {
    "OPENET_ID",
    "County",
    "Nearest_City_1",
    "Latitude",
    "Longitude",
}
REQUIRED_ANNUAL_COLUMNS = {"OPENET_ID", "year", "crop_code"}
REQUIRED_MONTHLY_COLUMNS = {"OPENET_ID", "datetime", "value"}
REQUIRED_MONTHLY_VARIABLES = {
    "AW",
    "ETDa",
    "ETa",
    "IRR_CU_VOLUMEadj",
    "NIWR",
    "PPT",
    "P_rz",
    "WS_C",
}


def _schema_columns(path: Path) -> set[str]:
    return set(pq.ParquetFile(path).schema.names)


def _file_check(path: Path, required_columns: set[str]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": str(path),
        "exists": path.is_file(),
        "readable": False,
        "columns_ok": False,
        "missing_columns": sorted(required_columns),
    }
    if not path.is_file():
        return result

    try:
        columns = _schema_columns(path)
    except (OSError, ValueError) as exc:
        result["error"] = str(exc)
        return result

    missing_columns = sorted(required_columns - columns)
    result.update(
        {
            "readable": True,
            "columns_ok": not missing_columns,
            "missing_columns": missing_columns,
        }
    )
    return result


def validate_openet_data(openet_dir: Path) -> dict[str, Any]:
    field_index = openet_dir / "field_index.parquet"
    annual_dir = openet_dir / "annual"
    monthly_dir = openet_dir / "monthly"

    annual_files = sorted(annual_dir.glob("*.parquet")) if annual_dir.is_dir() else []
    monthly_variables = sorted(path.name for path in monthly_dir.iterdir() if path.is_dir()) if monthly_dir.is_dir() else []
    missing_monthly_variables = sorted(REQUIRED_MONTHLY_VARIABLES - set(monthly_variables))

    annual_sample = (
        _file_check(annual_files[0], REQUIRED_ANNUAL_COLUMNS)
        if annual_files
        else {
            "path": None,
            "exists": False,
            "readable": False,
            "columns_ok": False,
            "missing_columns": sorted(REQUIRED_ANNUAL_COLUMNS),
        }
    )

    monthly_samples: dict[str, Any] = {}
    for variable in monthly_variables:
        variable_files = sorted((monthly_dir / variable).glob("*.parquet"))
        monthly_samples[variable] = (
            _file_check(variable_files[0], REQUIRED_MONTHLY_COLUMNS)
            if variable_files
            else {
                "path": None,
                "exists": False,
                "readable": False,
                "columns_ok": False,
                "missing_columns": sorted(REQUIRED_MONTHLY_COLUMNS),
            }
        )

    field_index_check = _file_check(field_index, REQUIRED_FIELD_INDEX_COLUMNS)
    ok = (
        field_index_check["columns_ok"]
        and bool(annual_files)
        and annual_sample["columns_ok"]
        and not missing_monthly_variables
        and all(sample["columns_ok"] for sample in monthly_samples.values())
    )

    return {
        "status": "ok" if ok else "error",
        "openet_dir": str(openet_dir),
        "field_index": field_index_check,
        "annual_file_count": len(annual_files),
        "annual_sample": annual_sample,
        "monthly_variables": monthly_variables,
        "missing_monthly_variables": missing_monthly_variables,
        "monthly_samples": monthly_samples,
    }


def parse_args() -> argparse.Namespace:
    default_dir = Path(__file__).resolve().parent.parent / "data" / "openet"
    parser = argparse.ArgumentParser(description="Validate SmartTap OpenET runtime Parquet data.")
    parser.add_argument("--openet-dir", type=Path, default=default_dir)
    parser.add_argument("--json-output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = validate_openet_data(args.openet_dir)
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())

