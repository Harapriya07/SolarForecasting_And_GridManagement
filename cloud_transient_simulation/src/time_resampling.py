"""Hourly-to-five-minute baseline interpolation."""
from __future__ import annotations
import pandas as pd
import numpy as np


def resample_hourly_power(df: pd.DataFrame, value_col: str, out_col: str, resolution_minutes: int) -> pd.DataFrame:
    """Treat hourly kWh values as one-hour average kW, then linearly interpolate to the target grid."""
    if resolution_minutes <= 0 or 60 % resolution_minutes != 0: raise ValueError("Resolution must divide 60.")
    parts=[]
    freq=f"{resolution_minutes}min"
    for keys,g in df.groupby(["feeder_id","pv_scenario_kwp","consumption_scenario"],dropna=False):
        g=g.sort_values("timestamp").drop_duplicates("timestamp")
        start=g.timestamp.min(); end=g.timestamp.max()+pd.Timedelta(hours=1)
        idx=pd.date_range(start,end,freq=freq, inclusive="left")
        s=g.set_index("timestamp")[value_col].astype(float)
        # hourly kWh over a one-hour interval is numerically equal to average kW.
        s=s.reindex(idx).interpolate(method="time",limit_direction="both")
        s=np.maximum(s.to_numpy(),0.0)
        out=pd.DataFrame({"timestamp":idx,"feeder_id":keys[0],"pv_scenario_kwp":keys[1],"consumption_scenario":keys[2],out_col:s})
        parts.append(out)
    return pd.concat(parts,ignore_index=True)


def make_high_resolution_baseline(combined: pd.DataFrame, resolution_minutes: int) -> pd.DataFrame:
    g=combined[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","generation_kwh"]].copy()
    c=combined[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","consumption_kwh"]].copy()
    gr=resample_hourly_power(g,"generation_kwh","baseline_generation_kw",resolution_minutes)
    cr=resample_hourly_power(c,"consumption_kwh","consumption_kw",resolution_minutes)
    out=gr.merge(cr,on=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario"],how="inner",validate="one_to_one")
    return out.sort_values(["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario"]).reset_index(drop=True)
