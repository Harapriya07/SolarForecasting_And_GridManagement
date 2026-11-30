from __future__ import annotations
import requests
import pandas as pd
from .utils import load_config, resolve_path

URL = "https://api.open-meteo.com/v1/forecast"
HOURLY = ["shortwave_radiation", "diffuse_radiation", "direct_normal_irradiance", "temperature_2m", "relative_humidity_2m", "cloud_cover", "wind_speed_10m", "precipitation"]

def refresh_forecast(output_path=None):
    cfg = load_config()
    params = {"latitude": cfg["project"]["latitude"], "longitude": cfg["project"]["longitude"], "hourly": ",".join(HOURLY), "timezone": "UTC", "wind_speed_unit": "ms", "forecast_days": 3}
    response = requests.get(URL, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    hourly = payload.get("hourly", {})
    if "time" not in hourly:
        raise ValueError("Open-Meteo response did not include hourly time values")
    retrieved = pd.Timestamp.now(tz="UTC")
    mapping = {"shortwave_radiation": "ghi_w_m2", "diffuse_radiation": "dhi_w_m2", "direct_normal_irradiance": "dni_w_m2", "temperature_2m": "temperature_c", "relative_humidity_2m": "relative_humidity_pct", "cloud_cover": "cloud_cover_pct", "wind_speed_10m": "wind_speed_ms", "precipitation": "precipitation_mm"}
    data = {"timestamp_source": hourly["time"], "timestamp_utc": pd.to_datetime(hourly["time"], utc=True)}
    for source, target in mapping.items():
        if source not in hourly:
            raise ValueError(f"Open-Meteo response missing required variable: {source}")
        data[target] = hourly[source]
    df = pd.DataFrame(data)
    df["timestamp_local"] = df["timestamp_utc"].dt.tz_convert(cfg["project"]["timezone"]).astype(str)
    df["forecast_retrieved_at_utc"] = retrieved.isoformat()
    df["is_future_at_retrieval"] = df["timestamp_utc"] > retrieved
    df["data_classification"] = "forecast"
    df["source_file"] = "Open-Meteo forecast API; refreshed by Phase 03"
    df["source_row_number"] = range(1, len(df) + 1)
    df = df.loc[df["is_future_at_retrieval"]].copy()
    if len(df) < int(cfg["forecast"]["horizon_hours"]):
        raise ValueError(f"API returned only {len(df)} future rows; at least {cfg['forecast']['horizon_hours']} required")
    output = output_path or resolve_path(cfg["inputs"]["open_meteo_forecast"])
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False)
    metadata = {"retrieved_at_utc": retrieved.isoformat(), "source_url": response.url, "latitude": payload.get("latitude"), "longitude": payload.get("longitude"), "timezone": payload.get("timezone"), "rows_saved": len(df), "classification": "forecast; model-derived forecast product"}
    output.with_suffix(".metadata.json").write_text(__import__("json").dumps(metadata, indent=2), encoding="utf-8")
    return output, metadata

if __name__ == "__main__":
    path, meta = refresh_forecast()
    print(f"Saved {meta['rows_saved']} future hourly records to {path}")
    print(f"Retrieved: {meta['retrieved_at_utc']}")
