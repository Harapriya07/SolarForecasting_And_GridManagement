from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scripts.common import get_logger
from scripts.download_nasa_power import download as download_nasa
from scripts.download_open_meteo import download_archive, download_forecast
from scripts.download_irradiance import download_nwic
from scripts.validate_downloads import run_validation

def main() -> int:
    parser = argparse.ArgumentParser(description="TX-ELE-02 Phase 01 raw data acquisition")
    parser.add_argument("--sources", choices=["all", "nasa", "open-meteo", "nwic"], default="all")
    parser.add_argument("--include-forward-nwic", action="store_true")
    parser.add_argument("--force", action="store_true", help="Preserve existing files; write refetch with a new name.")
    args = parser.parse_args()
    logger = get_logger()
    failures = []

    jobs = []
    if args.sources in ("all", "nasa"):
        jobs.append(("NASA POWER", lambda: download_nasa(force=args.force)))
    if args.sources in ("all", "open-meteo"):
        jobs.append(("Open-Meteo archive", lambda: download_archive(force=args.force)))
        jobs.append(("Open-Meteo forecast", lambda: download_forecast(force=args.force)))
    if args.sources in ("all", "nwic"):
        jobs.append(("NWIC Odisha telemetry", lambda: download_nwic(args.include_forward_nwic, args.force)))

    for label, job in jobs:
        try:
            result = job()
            logger.info("%s completed: %s", label, result)
        except Exception as exc:
            failures.append({"source": label, "error": str(exc)})
            logger.exception("%s failed; continuing to other sources.", label)

    report = run_validation()
    summary = {
        "attempted_sources": [label for label, _ in jobs],
        "failures": failures,
        "raw_file_count": report["raw_file_count"],
        "metadata_file_count": report["metadata_file_count"],
        "validation_report": "reports/data_quality_report.md",
    }
    print(json.dumps(summary, indent=2))
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
