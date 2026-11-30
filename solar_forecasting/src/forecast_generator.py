from __future__ import annotations
import pandas as pd
from .data_loader import load_forecast
from .pv_physical_model import add_scenario_forecasts
from .utils import load_config, resolve_path

def generate_forecast(output_path=None, *, now=None, refresh_required=True):
    cfg = load_config()
    weather, retrieved_at = load_forecast()
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    if now.tzinfo is None:
        now = now.tz_localize("UTC")
    else:
        now = now.tz_convert("UTC")
    age_hours = (now - retrieved_at).total_seconds() / 3600
    max_age = float(cfg["forecast"]["max_forecast_age_hours"])
    if refresh_required and age_hours > max_age:
        raise RuntimeError(f"Forecast is stale ({age_hours:.1f} hours old; maximum {max_age:g}). Run python -m src.refresh_forecast first.")
    weather = weather.loc[weather["timestamp_utc"] > now].head(int(cfg["forecast"]["horizon_hours"])).copy()
    if len(weather) < int(cfg["forecast"]["horizon_hours"]):
        raise RuntimeError(f"Only {len(weather)} future hourly records available; {cfg['forecast']['horizon_hours']} required. Refresh forecast.")
    weather["source"] = "Open-Meteo forecast API"
    weather["forecast_retrieved_at_utc"] = retrieved_at.isoformat()
    weather["forecast_age_hours_at_run"] = round(age_hours, 3)
    weather["location"] = cfg["project"]["location"]
    weather["location_query_point"] = "20.30126,85.81658 (representative point; not cluster-specific)"
    result = add_scenario_forecasts(weather, cfg, method="simplified_physics_informed_pv_baseline")
    output = output_path or resolve_path("data/predictions/solar_generation_forecast_24h.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    return result, output
