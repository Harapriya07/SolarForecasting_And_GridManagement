"""Deterministic smooth cloud attenuation model."""
from __future__ import annotations
from dataclasses import asdict
from datetime import datetime
import math
import pandas as pd
import numpy as np
from .config import CloudEvent


def smoothstep(x: np.ndarray | float) -> np.ndarray | float:
    x=np.clip(x,0.0,1.0)
    return x*x*(3.0-2.0*x)


def event_factor(timestamps: pd.DatetimeIndex, event: CloudEvent, intensity_params: dict, timezone: str) -> np.ndarray:
    p=intensity_params[event.intensity]
    start_clock=pd.Timestamp(event.start_time).time()
    base=pd.Timestamp(timestamps[0]).normalize()
    start=pd.Timestamp.combine(base.date(),start_clock).tz_localize(timezone)
    arrival=pd.Timedelta(minutes=int(p["arrival_minutes"]))
    duration=pd.Timedelta(minutes=event.duration_minutes)
    recovery=pd.Timedelta(minutes=int(p["recovery_minutes"]))
    cloud_start=start
    cloud_peak_start=start+arrival
    cloud_end=cloud_peak_start+duration
    recovery_end=cloud_end+recovery
    t=timestamps
    a=np.ones(len(t),dtype=float)
    pre=(t>=cloud_start)&(t<cloud_peak_start)
    if pre.any(): a[pre]=1-(p["max_attenuation_pct"]/100)*smoothstep(((t[pre]-cloud_start)/pd.Timedelta(minutes=1)))
    core=(t>=cloud_peak_start)&(t<cloud_end)
    a[core]=1-p["max_attenuation_pct"]/100
    rec=(t>=cloud_end)&(t<recovery_end)
    if rec.any(): a[rec]=(1-p["max_attenuation_pct"]/100)+p["max_attenuation_pct"]/100*smoothstep(((t[rec]-cloud_end)/pd.Timedelta(minutes=1)))
    return np.clip(a,0,1)


def build_attenuation(highres: pd.DataFrame, events: list[CloudEvent], intensity_params: dict, timezone: str, overlap_mode: str="multiplicative") -> pd.DataFrame:
    base=highres[["timestamp","feeder_id"]].drop_duplicates().sort_values(["feeder_id","timestamp"])
    event_rows=[]
    for event in events:
        scope=base if event.feeder_id is None else base[base.feeder_id==event.feeder_id]
        if scope.empty: continue
        vals=event_factor(pd.DatetimeIndex(scope.timestamp),event,intensity_params,timezone)
        tmp=scope.copy(); tmp["event_id"]=event.event_id; tmp["intensity"]=event.intensity; tmp["event_attenuation_factor"]=vals
        tmp=tmp[tmp["event_attenuation_factor"] < 1.0-1e-12].copy()
        event_rows.append(tmp)
    if event_rows:
        event_df=pd.concat(event_rows,ignore_index=True)
    else:
        event_df=pd.DataFrame(columns=["timestamp","feeder_id","event_id","intensity","event_attenuation_factor"])
    # Per timestamp, combine all event factors. Multiplication is bounded and avoids negative factors.
    combined=base.copy(); combined["cloud_attenuation_factor"]=1.0; combined["active_event_count"]=0
    if not event_df.empty:
        for (feeder,ts),grp in event_df.groupby(["feeder_id","timestamp"]):
            factor=float(np.prod(grp.event_attenuation_factor)) if overlap_mode=="multiplicative" else float(np.min(grp.event_attenuation_factor))
            mask=(combined.feeder_id==feeder)&(combined.timestamp==ts)
            combined.loc[mask,"cloud_attenuation_factor"]=np.clip(factor,0,1)
            combined.loc[mask,"active_event_count"]=len(grp)
    return event_df,combined


def event_registry(events: list[CloudEvent], intensity_params: dict) -> pd.DataFrame:
    rows=[]
    for e in events:
        p=intensity_params[e.intensity]
        rows.append({**asdict(e),"max_attenuation_pct":p["max_attenuation_pct"],"arrival_minutes":p["arrival_minutes"],"recovery_minutes":p["recovery_minutes"]})
    return pd.DataFrame(rows)
