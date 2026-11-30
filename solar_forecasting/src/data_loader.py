from __future__ import annotations
from pathlib import Path
import pandas as pd
from .utils import load_config, resolve_path

HIST_GHI_PREFIX = "ghi_w_m2__"
HIST_TEMP_PREFIX = "temperature_c__"

class DataValidationError(ValueError):
    pass

def _find_prefixed(columns, prefix):
    matches = [c for c in columns if c.startswith(prefix)]
    if len(matches) != 1:
        raise DataValidationError(f"Expected exactly one column beginning {prefix!r}; found {matches}")
    return matches[0]

def load_historical(path=None) -> pd.DataFrame:
    cfg = load_config()
    p = Path(path) if path else resolve_path(cfg["inputs"]["historical_open_meteo"])
    df = pd.read_csv(p)
    ghi_col = _find_prefixed(df.columns, HIST_GHI_PREFIX)
    temp_col = _find_prefixed(df.columns, HIST_TEMP_PREFIX)
    out = pd.DataFrame({
        "timestamp_utc": pd.to_datetime(df["timestamp_utc"], utc=True, errors="coerce"),
        "timestamp_local": pd.to_datetime(df["timestamp_local"], errors="coerce"),
        "ghi_w_m2": pd.to_numeric(df[ghi_col], errors="coerce"),
        "temperature_c": pd.to_numeric(df[temp_col], errors="coerce"),
        "source": "Open-Meteo archive/reanalysis; model-derived",
    })
    out = out.dropna(subset=["timestamp_utc", "ghi_w_m2", "temperature_c"]).sort_values("timestamp_utc")
    if out.empty:
        raise DataValidationError("Historical dataset has no valid timestamp/GHI/temperature rows")
    if (out["ghi_w_m2"] < 0).any():
        raise DataValidationError("Negative GHI values found after Phase 02 validation")
    return out.reset_index(drop=True)

def load_nasa_comparison(path=None) -> pd.DataFrame:
    cfg = load_config()
    p = Path(path) if path else resolve_path(cfg["inputs"]["nasa_power"])
    df = pd.read_csv(p)
    required = {"timestamp_utc", "ghi_w_m2", "temperature_c"}
    if not required.issubset(df.columns):
        raise DataValidationError(f"NASA comparison file missing columns: {sorted(required-set(df.columns))}")
    out = df[["timestamp_utc", "ghi_w_m2", "temperature_c"]].copy()
    out["timestamp_utc"] = pd.to_datetime(out["timestamp_utc"], utc=True, errors="coerce")
    out["ghi_w_m2"] = pd.to_numeric(out["ghi_w_m2"], errors="coerce")
    out["temperature_c"] = pd.to_numeric(out["temperature_c"], errors="coerce")
    return out.dropna().sort_values("timestamp_utc").reset_index(drop=True)

def load_forecast(path=None) -> tuple[pd.DataFrame, pd.Timestamp]:
    cfg = load_config()
    p = Path(path) if path else resolve_path(cfg["inputs"]["open_meteo_forecast"])
    df = pd.read_csv(p)
    required = {"timestamp_utc", "ghi_w_m2", "temperature_c", "is_future_at_retrieval", "forecast_retrieved_at_utc"}
    if not required.issubset(df.columns):
        raise DataValidationError(f"Forecast file missing columns: {sorted(required-set(df.columns))}")
    future_flag = df["is_future_at_retrieval"].astype(str).str.strip().str.lower().map({"true": True, "false": False, "1": True, "0": False})
    if future_flag.isna().any():
        raise DataValidationError("is_future_at_retrieval contains unrecognized values")
    df = df.loc[future_flag].copy()
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True, errors="coerce")
    retrieved = pd.to_datetime(df["forecast_retrieved_at_utc"], utc=True, errors="coerce").dropna()
    if retrieved.empty:
        raise DataValidationError("No valid forecast retrieval timestamp")
    if retrieved.nunique() != 1:
        raise DataValidationError("Forecast rows contain inconsistent retrieval timestamps")
    retrieved_at = retrieved.iloc[0]
    for c in ["ghi_w_m2", "temperature_c"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["timestamp_utc", "ghi_w_m2", "temperature_c"]).sort_values("timestamp_utc")
    if df.empty:
        raise DataValidationError("No future forecast rows remain after validation")
    return df.reset_index(drop=True), retrieved_at
