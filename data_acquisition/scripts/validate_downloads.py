from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from scripts.common import PACKAGE_ROOT, get_logger

def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(PACKAGE_ROOT)).replace("\\\\", "/")
    except ValueError:
        return str(path)

TIME_CANDIDATES = {
    "time", "timestamp", "datetime", "date_time", "valid_time", "date",
    "observation_time", "datetime_utc", "datetime_local"
}

def validate_json_file(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    issues: list[str] = []
    if not isinstance(payload, dict):
        return {"file": str(path), "status": "invalid", "issues": ["Top-level JSON must be an object."]}
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        return {"file": str(path), "status": "invalid", "issues": ["Missing hourly object."]}
    times = hourly.get("time")
    if not isinstance(times, list) or not times:
        issues.append("Missing or empty hourly.time array.")
    else:
        parsed = pd.to_datetime(pd.Series(times), errors="coerce")
        if parsed.isna().any():
            issues.append(f"{int(parsed.isna().sum())} unparseable timestamps.")
        if parsed.duplicated().any():
            issues.append("Duplicate timestamps found.")
        if not parsed.is_monotonic_increasing:
            issues.append("Timestamps are not increasing.")
    required = [
        "shortwave_radiation", "temperature_2m", "relative_humidity_2m",
        "cloud_cover", "wind_speed_10m", "precipitation"
    ]
    missing = [name for name in required if name not in hourly]
    if missing:
        issues.append("Missing expected variables: " + ", ".join(missing))
    lengths = {key: len(value) for key, value in hourly.items() if isinstance(value, list)}
    if lengths and len(set(lengths.values())) != 1:
        issues.append("Hourly variable arrays have inconsistent lengths.")
    null_counts = {
        key: sum(value is None for value in values)
        for key, values in hourly.items() if isinstance(values, list)
    }
    return {
        "file": display_path(path),
        "format": "json",
        "status": "valid" if not issues else "warning",
        "records": len(times) if isinstance(times, list) else 0,
        "variables": list(hourly.keys()),
        "null_counts": null_counts,
        "issues": issues,
    }

def find_csv_header(path: Path) -> tuple[int, list[str]]:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        for index, line in enumerate(handle):
            cells = next(csv.reader([line]))
            normalized = [cell.strip().strip('"').upper() for cell in cells]
            if any(cell in {"YEAR", "TIMESTAMP", "TIME", "DATE", "DATETIME", "VALID_TIME"} for cell in normalized):
                return index, cells
    return 0, []

def validate_csv_file(path: Path) -> dict[str, Any]:
    issues: list[str] = []
    try:
        header_line, columns = find_csv_header(path)
        frame = pd.read_csv(path, skiprows=header_line, comment="#")
    except Exception as exc:
        return {"file": str(path), "format": "csv", "status": "invalid", "issues": [str(exc)]}
    if frame.empty:
        issues.append("CSV has no data rows.")
    if frame.columns.duplicated().any():
        issues.append("Duplicate column names.")
    normalized = {str(column).strip().lower() for column in frame.columns}
    time_column = next((column for column in frame.columns if str(column).strip().lower() in TIME_CANDIDATES), None)
    if time_column is not None:
        parsed = pd.to_datetime(frame[time_column], errors="coerce")
        if parsed.isna().any():
            issues.append(f"{int(parsed.isna().sum())} unparseable values in {time_column}.")
    elif {"year", "mo", "dy", "hr"}.issubset(normalized):
        lookup = {str(c).strip().lower(): c for c in frame.columns}
        parsed = pd.to_datetime({
            "year": frame[lookup["year"]],
            "month": frame[lookup["mo"]],
            "day": frame[lookup["dy"]],
            "hour": frame[lookup["hr"]],
        }, errors="coerce")
        if parsed.isna().any():
            issues.append(f"{int(parsed.isna().sum())} invalid YEAR/MO/DY/HR combinations.")
    else:
        issues.append("No recognized timestamp column or NASA YEAR/MO/DY/HR fields; inspect source schema manually.")
    null_counts = {str(c): int(frame[c].isna().sum()) for c in frame.columns}
    return {
        "file": display_path(path),
        "format": "csv",
        "status": "valid" if not issues else "warning",
        "records": int(len(frame)),
        "columns": [str(c) for c in frame.columns],
        "null_counts": null_counts,
        "issues": issues,
    }

def validate_metadata_files() -> list[dict[str, Any]]:
    folder = PACKAGE_ROOT / "data" / "raw" / "metadata"
    results = []
    for path in sorted(folder.glob("*.metadata.json")):
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
            required = {"provider", "source_url", "retrieved_at_utc", "bytes", "sha256", "classification", "raw_file"}
            missing = sorted(required - set(metadata))
            results.append({
                "file": display_path(path),
                "status": "valid" if not missing else "invalid",
                "missing_fields": missing,
            })
        except Exception as exc:
            results.append({"file": display_path(path), "status": "invalid", "issues": [str(exc)]})
    return results

def run_validation() -> dict[str, Any]:
    raw = PACKAGE_ROOT / "data" / "raw"
    results: list[dict[str, Any]] = []
    for path in sorted(raw.rglob("*")):
        if not path.is_file() or path.parent.name == "metadata":
            continue
        if path.suffix.lower() == ".json":
            results.append(validate_json_file(path))
        elif path.suffix.lower() == ".csv":
            results.append(validate_csv_file(path))
    metadata_results = validate_metadata_files()
    report = {
        "generated_at_utc": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "raw_file_count": len(results),
        "metadata_file_count": len(metadata_results),
        "files": results,
        "metadata": metadata_results,
        "policy": "Validation only. No raw file is cleaned, modified or overwritten.",
    }
    report_path = PACKAGE_ROOT / "reports" / "data_quality_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Data Quality Validation — Execution Report",
        "",
        f"- Generated (UTC): {report['generated_at_utc']}",
        f"- Raw files found: {len(results)}",
        f"- Metadata sidecars found: {len(metadata_results)}",
        "",
        "## Files",
    ]
    if not results:
        lines.append("No raw data files have been acquired yet. Run the acquisition pipeline first.")
    for item in results:
        lines.append(f"- **{item['file']}** — {item['status']}; records={item.get('records', 'n/a')}")
        for issue in item.get("issues", []):
            lines.append(f"  - {issue}")
    lines += ["", "## Metadata sidecars"]
    if not metadata_results:
        lines.append("No download metadata sidecars found.")
    for item in metadata_results:
        lines.append(f"- {item['file']} — {item['status']}")
    (PACKAGE_ROOT / "reports" / "data_quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    get_logger().info("Validation report written: %s", report_path)
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    result = run_validation()
    print(json.dumps({
        "raw_file_count": result["raw_file_count"],
        "metadata_file_count": result["metadata_file_count"],
        "report": "reports/data_quality_report.md",
    }, indent=2))
