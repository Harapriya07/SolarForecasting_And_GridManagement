from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
import yaml
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PACKAGE_ROOT / ".env")

def load_config() -> dict[str, Any]:
    path = PACKAGE_ROOT / "config" / "data_sources.yaml"
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)

def get_logger() -> logging.Logger:
    log_dir = PACKAGE_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("tx_ele_02_phase01")
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler = logging.FileHandler(log_dir / "acquisition.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger

def make_session() -> requests.Session:
    retries = int(os.getenv("MAX_RETRIES", "4"))
    backoff = float(os.getenv("RETRY_BACKOFF_SECONDS", "2"))
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        status=retries,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "TX-ELE-02-Phase01-Student-Research/1.0"})
    return session

def request_timeout() -> int:
    return int(os.getenv("REQUEST_TIMEOUT_SECONDS", "45"))

def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()

def unique_destination(path: Path, force: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return path
    if not force:
        raise FileExistsError(f"Refusing to overwrite existing raw file: {path}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return path.with_name(f"{path.stem}.refetch_{stamp}{path.suffix}")

def validate_response(response: requests.Response, expected: str = "any") -> None:
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError(f"HTTP {response.status_code} for {response.url}", response=response)
    body = response.content
    if not body:
        raise ValueError(f"Empty response from {response.url}")
    content_type = response.headers.get("Content-Type", "").lower()
    prefix = body[:500].lstrip().lower()
    if b"<html" in prefix or b"<!doctype html" in prefix:
        raise ValueError(f"Received HTML instead of data from {response.url}")
    if expected == "json":
        if "json" not in content_type and not prefix.startswith((b"{", b"[")):
            raise ValueError(f"Expected JSON; received Content-Type={content_type}")
        json.loads(body.decode("utf-8-sig"))
    elif expected == "csv":
        if "csv" not in content_type and b"," not in body[:2000]:
            raise ValueError(f"Expected CSV; received Content-Type={content_type}")

def save_download(
    response: requests.Response,
    destination: Path,
    *,
    provider: str,
    classification: str,
    query_parameters: dict[str, Any],
    force: bool = False,
    notes: str = "",
) -> Path:
    validate_response(response, expected="json" if destination.suffix.lower() == ".json" else "csv")
    actual_path = unique_destination(destination, force=force)
    payload = response.content
    actual_path.write_bytes(payload)
    metadata = {
        "provider": provider,
        "source_url": response.url,
        "query_parameters": query_parameters,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_status": response.status_code,
        "content_type": response.headers.get("Content-Type"),
        "bytes": len(payload),
        "sha256": sha256_bytes(payload),
        "classification": classification,
        "raw_file": str(actual_path.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
        "notes": notes,
    }
    metadata_path = PACKAGE_ROOT / "data" / "raw" / "metadata" / f"{actual_path.stem}.metadata.json"
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    get_logger().info("Saved %s (%s bytes); metadata=%s", actual_path, len(payload), metadata_path)
    return actual_path

def get_json(url: str, params: dict[str, Any]) -> requests.Response:
    response = make_session().get(url, params=params, timeout=request_timeout())
    validate_response(response, expected="json")
    return response

def get_csv(url: str, params: dict[str, Any] | None = None) -> requests.Response:
    response = make_session().get(url, params=params, timeout=request_timeout())
    validate_response(response, expected="csv")
    return response

def env_date(name: str, default: str) -> str:
    value = os.getenv(name, default)
    datetime.strptime(value, "%Y-%m-%d")
    return value

def record_failure(provider: str, url: str, error: Exception) -> None:
    get_logger().exception("%s acquisition failed for %s: %s", provider, url, error)
