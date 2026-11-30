from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

LOG = logging.getLogger(__name__)


def discover_csvs(project_root: Path, phase_name: str) -> list[Path]:
    phase_dir = project_root / phase_name
    if not phase_dir.exists():
        return []
    return sorted(phase_dir.rglob("*.csv"))


def _find_column(columns: Iterable[str], candidates: list[str]) -> str | None:
    normalized = {str(c).strip().lower().replace(" ", "_"): c for c in columns}
    for candidate in candidates:
        key = candidate.lower().replace(" ", "_")
        if key in normalized:
            return normalized[key]
    for c in columns:
        low = str(c).lower()
        if any(candidate.lower() in low for candidate in candidates):
            return c
    return None


def _read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if df.empty:
        return df
    ts = _find_column(df.columns, ["timestamp", "datetime", "date_time", "time", "date"])
    if ts:
        df[ts] = pd.to_datetime(df[ts], errors="coerce")
        df = df.rename(columns={ts: "timestamp"})
    return df


def load_phase03_generation(project_root: Path, reference_capacity_kwp: float) -> tuple[pd.DataFrame, dict]:
    candidates = discover_csvs(project_root, "phase_03_solar_forecasting")
    generation_terms = ["generation", "solar", "pv", "forecast"]
    best = None
    best_score = -1
    for path in candidates:
        try:
            df = _read_csv(path)
        except Exception as exc:
            LOG.warning("Could not read %s: %s", path, exc)
            continue
        if "timestamp" not in df:
            continue
        gen = _find_column(df.columns, generation_terms)
        if not gen:
            continue
        score = len(df) + (100000 if "generation" in str(gen).lower() else 0)
        if score > best_score:
            best, best_score = (path, df, gen), score
    if best:
        path, df, gen = best
        capacity_col = _find_column(df.columns, ["capacity_kwp", "pv_capacity", "capacity", "kwp"])
        scenario_col = _find_column(df.columns, ["scenario", "capacity_scenario"])
        result = pd.DataFrame({"timestamp": pd.to_datetime(df["timestamp"]), "generation": pd.to_numeric(df[gen], errors="coerce")})
        if capacity_col:
            result["reference_capacity_kwp"] = pd.to_numeric(df[capacity_col], errors="coerce")
        else:
            result["reference_capacity_kwp"] = reference_capacity_kwp
        if scenario_col:
            result["pv_scenario"] = df[scenario_col].astype(str)
        else:
            result["pv_scenario"] = f"{reference_capacity_kwp:g} kWp"
        result = result.dropna(subset=["timestamp", "generation"]).sort_values("timestamp")
        return result, {"source": str(path), "fallback_used": False, "generation_column": str(gen)}
    return pd.DataFrame(), {"source": None, "fallback_used": True, "reason": "No usable Phase 03 generation CSV was available."}


def load_phase04_consumption(project_root: Path) -> tuple[pd.DataFrame, dict]:
    candidates = discover_csvs(project_root, "phase_04_grid_injection")
    for path in candidates:
        try:
            df = _read_csv(path)
        except Exception:
            continue
        if "timestamp" not in df:
            continue
        col = _find_column(df.columns, ["consumption", "load", "demand"])
        if col:
            result = pd.DataFrame({"timestamp": pd.to_datetime(df["timestamp"]), "consumption": pd.to_numeric(df[col], errors="coerce")})
            scenario = _find_column(df.columns, ["scenario"])
            if scenario:
                result["consumption_scenario"] = df[scenario].astype(str).str.upper()
            result = result.dropna(subset=["timestamp", "consumption"])
            return result, {"source": str(path), "fallback_used": False, "consumption_column": str(col)}
    return pd.DataFrame(), {"source": None, "fallback_used": True, "reason": "No usable Phase 04 consumption CSV was available; synthetic demand is generated."}


def make_fallback_generation(cfg: dict) -> pd.DataFrame:
    start = pd.Timestamp(cfg["engine"]["fallback_start"])
    periods = int(cfg["engine"]["fallback_days"]) * 24
    ts = pd.date_range(start, periods=periods, freq="h")
    hour = ts.hour.to_numpy()
    daylight = np.maximum(0, np.sin(np.pi * (hour - 6) / 12))
    cloud_cycle = 0.82 + 0.12 * np.sin(np.arange(periods) * 2 * np.pi / 72)
    per_kw = np.clip(daylight * cloud_cycle, 0, 1)
    # Daily energy is intentionally illustrative, not a calibrated field model.
    return pd.DataFrame({"timestamp": ts, "generation": per_kw * cfg["engine"]["reference_pv_capacity_kwp"], "reference_capacity_kwp": cfg["engine"]["reference_pv_capacity_kwp"], "pv_scenario": f"{cfg['engine']['reference_pv_capacity_kwp']:g} kWp"})
