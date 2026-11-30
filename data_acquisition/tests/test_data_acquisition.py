from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import requests

from scripts.common import validate_response, sha256_bytes
from scripts.validate_downloads import validate_json_file, validate_csv_file

class FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200, content_type: str = "application/json", url: str = "https://example.test/data"):
        self.content = content
        self.status_code = status_code
        self.headers = {"Content-Type": content_type}
        self.url = url

def test_api_response_validation_accepts_json():
    response = FakeResponse(b'{"hourly":{"time":["2024-01-01T00:00"]}}')
    validate_response(response, "json")

def test_api_response_validation_rejects_html():
    response = FakeResponse(b"<!doctype html><html>error</html>", content_type="text/html")
    with pytest.raises(ValueError):
        validate_response(response, "json")

def test_api_response_validation_rejects_http_error():
    response = FakeResponse(b'{"error":"bad"}', status_code=503)
    with pytest.raises(requests.HTTPError):
        validate_response(response, "json")

def test_downloaded_file_existence_and_hash(tmp_path: Path):
    target = tmp_path / "sample.csv"
    target.write_bytes(b"time,value\n2024-01-01T00:00,1\n")
    assert target.exists()
    assert sha256_bytes(target.read_bytes()) == sha256_bytes(b"time,value\n2024-01-01T00:00,1\n")

def test_json_required_columns_timestamp_and_null_detection(tmp_path: Path):
    target = tmp_path / "open_meteo.json"
    target.write_text(json.dumps({
        "hourly": {
            "time": ["2024-01-01T00:00", "2024-01-01T01:00"],
            "shortwave_radiation": [0, None],
            "temperature_2m": [20.0, 21.0],
            "relative_humidity_2m": [80, 82],
            "cloud_cover": [20, 25],
            "wind_speed_10m": [2.0, 2.2],
            "precipitation": [0, 0]
        }
    }), encoding="utf-8")
    result = validate_json_file(target)
    assert result["status"] == "valid"
    assert result["records"] == 2
    assert result["null_counts"]["shortwave_radiation"] == 1

def test_json_detects_invalid_timestamp_and_missing_variable(tmp_path: Path):
    target = tmp_path / "bad.json"
    target.write_text(json.dumps({
        "hourly": {
            "time": ["not-a-time"],
            "shortwave_radiation": [0],
            "temperature_2m": [20],
            "relative_humidity_2m": [80]
        }
    }), encoding="utf-8")
    result = validate_json_file(target)
    assert result["status"] == "warning"
    assert any("unparseable" in issue for issue in result["issues"])
    assert any("Missing expected variables" in issue for issue in result["issues"])

def test_csv_timestamp_parsing_and_missing_values(tmp_path: Path):
    target = tmp_path / "simple.csv"
    target.write_text("time,ghi,temperature\n2024-01-01T00:00,0,25\nbad-time,,26\n", encoding="utf-8")
    result = validate_csv_file(target)
    assert result["status"] == "warning"
    assert any("unparseable" in issue for issue in result["issues"])
    assert result["null_counts"]["ghi"] == 1

def test_nasa_power_year_month_day_hour_timestamp(tmp_path: Path):
    target = tmp_path / "nasa.csv"
    target.write_text("# NASA POWER\nYEAR,MO,DY,HR,T2M\n2024,1,1,0,25\n2024,1,1,1,24\n", encoding="utf-8")
    result = validate_csv_file(target)
    assert result["status"] == "valid"
    assert result["records"] == 2
