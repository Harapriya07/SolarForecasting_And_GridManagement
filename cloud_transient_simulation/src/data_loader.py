"""Load and validate Phase 08 feeder-level baseline data."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

GEN_COLS={"timestamp","feeder_id","pv_scenario_kwp","generation_kwh"}
CONS_COLS={"timestamp","feeder_id","consumption_scenario","consumption_kwh"}


def _parse_timestamps(series: pd.Series, timezone: str) -> pd.Series:
    parsed=pd.to_datetime(series, format="mixed", errors="coerce")
    if parsed.isna().any():
        raise ValueError("Input contains invalid timestamps.")
    if parsed.dt.tz is None:
        return parsed.dt.tz_localize(timezone)
    return parsed.dt.tz_convert(timezone)


def load_phase08(output_dir: Path, timezone: str) -> tuple[pd.DataFrame,pd.DataFrame]:
    gen_path=output_dir/"feeder_generation_timeseries.csv"
    cons_path=output_dir/"feeder_consumption_timeseries.csv"
    if not gen_path.exists() or not cons_path.exists():
        raise FileNotFoundError(f"Phase 08 outputs not found under {output_dir}. Expected {gen_path.name} and {cons_path.name}.")
    gen=pd.read_csv(gen_path)
    cons=pd.read_csv(cons_path)
    if set(gen.columns)!=GEN_COLS:
        missing=GEN_COLS-set(gen.columns); extra=set(gen.columns)-GEN_COLS
        raise ValueError(f"Generation columns mismatch. Missing={sorted(missing)}, extra={sorted(extra)}")
    if set(cons.columns)!=CONS_COLS:
        missing=CONS_COLS-set(cons.columns); extra=set(cons.columns)-CONS_COLS
        raise ValueError(f"Consumption columns mismatch. Missing={sorted(missing)}, extra={sorted(extra)}")
    gen["timestamp"]=_parse_timestamps(gen["timestamp"],timezone)
    cons["timestamp"]=_parse_timestamps(cons["timestamp"],timezone)
    for df,name,value_cols in [(gen,"generation",["generation_kwh"]),(cons,"consumption",["consumption_kwh"])]:
        if df[value_cols].isna().any().any(): raise ValueError(f"{name} contains missing numeric values.")
        if (df[value_cols]<0).any().any(): raise ValueError(f"{name} contains negative values.")
        if df.duplicated(subset=["timestamp","feeder_id"]+(["pv_scenario_kwp"] if name=="generation" else ["consumption_scenario"]),keep=False).any():
            raise ValueError(f"Duplicate {name} feeder/timestamp/scenario records detected.")
    if gen["pv_scenario_kwp"].isna().any() or (gen["pv_scenario_kwp"]<=0).any(): raise ValueError("Invalid PV scenario capacity.")
    if cons["consumption_scenario"].isna().any(): raise ValueError("Missing consumption scenario.")
    return gen.sort_values(["timestamp","feeder_id","pv_scenario_kwp"]).reset_index(drop=True), cons.sort_values(["timestamp","feeder_id","consumption_scenario"]).reset_index(drop=True)


def select_simulation_window(gen: pd.DataFrame, cons: pd.DataFrame, date_str: str, window_hours: int, timezone: str) -> tuple[pd.DataFrame,pd.DataFrame]:
    start=pd.Timestamp(date_str, tz=timezone)
    end=start+pd.Timedelta(hours=window_hours)
    g=gen[(gen.timestamp>=start)&(gen.timestamp<end)].copy()
    c=cons[(cons.timestamp>=start)&(cons.timestamp<end)].copy()
    if g.empty or c.empty: raise ValueError(f"Simulation date/window unavailable: {date_str} for {window_hours} hours.")
    expected=int(window_hours*60/60)
    g_times=g.timestamp.drop_duplicates(); c_times=c.timestamp.drop_duplicates()
    if len(g_times)<expected or len(c_times)<expected:
        raise ValueError("Selected simulation window does not contain sufficient hourly observations.")
    return g,c


def combine_scenarios(gen: pd.DataFrame, cons: pd.DataFrame, pv_scenarios: tuple[float,...], cons_scenarios: tuple[str,...]) -> pd.DataFrame:
    g=gen[gen.pv_scenario_kwp.isin(pv_scenarios)].copy()
    c=cons[cons.consumption_scenario.isin(cons_scenarios)].copy()
    if g.empty or c.empty: raise ValueError("Requested scenario selection is absent from Phase 08 data.")
    # Intentional Cartesian expansion across independent PV and consumption scenario dimensions.
    keys=["timestamp","feeder_id"]
    merged=g.merge(c,on=keys,how="inner",validate="many_to_many",suffixes=("","_cons"))
    if merged.empty: raise ValueError("No aligned feeder/timestamp records after scenario combination.")
    return merged
