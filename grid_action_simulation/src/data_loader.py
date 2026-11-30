from __future__ import annotations
from pathlib import Path
import pandas as pd

PHASE10_FILE = "voltage_estimation_timeseries.csv"
PHASE09_MAIN = "cloud_adjusted_injection_timeseries.csv"
PHASE09_BASE = "baseline_high_resolution_timeseries.csv"
KEYS = ["timestamp", "feeder_id", "pv_scenario_kwp", "consumption_scenario"]

P10_REQUIRED = set(KEYS + ["bus_id", "condition", "load_kw", "pv_generation_kw", "net_injection_kw", "p_downstream_kw", "q_downstream_kvar", "voltage_v_ll", "voltage_pu", "voltage_deviation_pct", "risk_classification"])
P9_REQUIRED = set(KEYS + ["baseline_generation_kw", "cloud_adjusted_generation_kw", "consumption_kw", "baseline_net_injection_kw", "cloud_net_injection_kw"])

def _read(path: Path, required: set[str]) -> pd.DataFrame:
    if not path.exists(): raise FileNotFoundError(f"Required input not found: {path}")
    df = pd.read_csv(path)
    missing = required - set(df.columns)
    if missing: raise ValueError(f"{path.name} missing columns: {sorted(missing)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    if df["timestamp"].isna().any(): raise ValueError(f"{path.name} contains invalid timestamps.")
    return df

def _normalize(df: pd.DataFrame, timezone: str) -> pd.DataFrame:
    out = df.copy()
    out["feeder_id"] = out["feeder_id"].astype(str)
    out["pv_scenario_kwp"] = pd.to_numeric(out["pv_scenario_kwp"], errors="coerce")
    out["consumption_scenario"] = out["consumption_scenario"].astype(str)
    if out["timestamp"].dt.tz is None: out["timestamp"] = out["timestamp"].dt.tz_localize(timezone)
    else: out["timestamp"] = out["timestamp"].dt.tz_convert(timezone)
    return out

def load_inputs(root: Path, simulation: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    p10dir = Path(simulation["phase10_output_dir"])
    p9dir = Path(simulation["phase09_output_dir"])
    if not p10dir.is_absolute(): p10dir = (root / p10dir).resolve()
    if not p9dir.is_absolute(): p9dir = (root / p9dir).resolve()
    p10 = _normalize(_read(p10dir / PHASE10_FILE, P10_REQUIRED), simulation["timezone"])
    p9 = _normalize(_read(p9dir / PHASE09_MAIN, P9_REQUIRED), simulation["timezone"])
    p9base = _normalize(_read(p9dir / PHASE09_BASE, set(KEYS + ["baseline_generation_kw", "consumption_kw", "cloud_attenuation_factor"])), simulation["timezone"])
    for name, df in (("phase10", p10), ("phase09", p9), ("phase09_baseline", p9base)):
        if df.duplicated(KEYS + (["bus_id", "condition"] if name == "phase10" else [])).any():
            raise ValueError(f"Duplicate decision/input records in {name}.")
    p10_keys = set(map(tuple, p10[KEYS].drop_duplicates().astype(str).to_numpy()))
    p9_keys = set(map(tuple, p9[KEYS].astype(str).to_numpy()))
    if not p9_keys.issubset(p10_keys): raise ValueError("Phase 09 scenario keys are not covered by Phase 10 records.")
    p10_base = p10[p10["condition"].astype(str).str.upper().eq("BASELINE")].copy()
    if p10_base.empty:
        # Phase 10 uses condition values BASELINE/CLOUD in its output contract; keep strict but readable.
        raise ValueError("Phase 10 input contains no BASELINE condition records.")
    return p10, p9, p9base
