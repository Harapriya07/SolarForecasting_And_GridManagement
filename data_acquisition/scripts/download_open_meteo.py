from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

from scripts.common import (
    PACKAGE_ROOT, env_date, get_logger, load_config, get_json, save_download
)

def _download(kind: str, start_date: str | None = None, end_date: str | None = None,
              forecast_days: int | None = None, force: bool = False) -> Path:
    config = load_config()
    point = config["weather_query_point"]
    source_key = "open_meteo_archive" if kind == "archive" else "open_meteo_forecast"
    source = config["sources"][source_key]
    params: dict[str, Any] = {
        "latitude": point["latitude"],
        "longitude": point["longitude"],
        "hourly": ",".join(source["hourly_variables"]),
        "timezone": source["timezone"],
        "wind_speed_unit": source["wind_speed_unit"],
    }
    if kind == "archive":
        start_date = start_date or env_date("START_DATE", "2024-01-01")
        end_date = end_date or env_date("END_DATE", "2024-12-31")
        if end_date < start_date:
            raise ValueError("END_DATE must be on or after START_DATE")
        params.update({"start_date": start_date, "end_date": end_date})
        suffix = f"{start_date}_{end_date}"
        classification = "reanalysis_model_derived"
    else:
        forecast_days = forecast_days or int(os.getenv("FORECAST_DAYS", str(source["forecast_days"])))
        if not 1 <= forecast_days <= 16:
            raise ValueError("forecast_days must be between 1 and 16")
        params["forecast_days"] = forecast_days
        suffix = f"{forecast_days}days"
        classification = "forecast"

    destination = PACKAGE_ROOT / "data" / "raw" / "weather" / (
        f"open_meteo_{kind}_bhubaneswar_{suffix}.json"
    )
    if destination.exists() and not force:
        get_logger().info("Skipping existing raw file: %s", destination)
        return destination

    response = get_json(source["endpoint"], params)
    return save_download(
        response, destination, provider=source["provider"],
        classification=classification, query_parameters=params,
        force=force,
        notes="Raw hourly Open-Meteo response. Solar-radiation variables are preceding-hour means; inspect metadata and units.",
    )

def download_archive(start_date: str | None = None, end_date: str | None = None,
                     force: bool = False) -> Path:
    return _download("archive", start_date, end_date, force=force)

def download_forecast(forecast_days: int | None = None, force: bool = False) -> Path:
    return _download("forecast", forecast_days=forecast_days, force=force)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["archive", "forecast", "both"], default="both")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--forecast-days", type=int, default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.kind in ("archive", "both"):
        print(download_archive(args.start, args.end, args.force))
    if args.kind in ("forecast", "both"):
        print(download_forecast(args.forecast_days, args.force))
