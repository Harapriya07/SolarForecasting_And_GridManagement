from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from scripts.common import (
    PACKAGE_ROOT, env_date, get_logger, load_config, get_csv, save_download
)

def download(start_date: str | None = None, end_date: str | None = None, force: bool = False) -> Path:
    config = load_config()
    source = config["sources"]["nasa_power"]
    point = config["weather_query_point"]
    start_date = start_date or env_date("START_DATE", "2024-01-01")
    end_date = end_date or env_date("END_DATE", "2024-12-31")
    if end_date < start_date:
        raise ValueError("END_DATE must be on or after START_DATE")

    params = {
        "parameters": ",".join(source["parameters"]),
        "community": source["community"],
        "longitude": point["longitude"],
        "latitude": point["latitude"],
        "start": start_date.replace("-", ""),
        "end": end_date.replace("-", ""),
        "format": source["format"],
        "time-standard": source["time_standard"],
    }
    url = source["endpoint"]
    destination = PACKAGE_ROOT / "data" / "raw" / "weather" / (
        f"nasa_power_hourly_bhubaneswar_{start_date}_{end_date}.csv"
    )
    if destination.exists() and not force:
        get_logger().info("Skipping existing raw file: %s", destination)
        return destination

    response = get_csv(url, params)
    return save_download(
        response, destination, provider=source["provider"],
        classification=source["classification"], query_parameters=params,
        force=force,
        notes="Raw hourly POWER response. Preserve returned header/metadata and verify units before analysis.",
    )

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    path = download(args.start, args.end, args.force)
    print(path)
