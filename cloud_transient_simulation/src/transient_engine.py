"""Orchestration of high-resolution cloud transient calculations."""
from __future__ import annotations
import pandas as pd
from .cloud_model import build_attenuation
from .injection_engine import calculate_injection
from .variability import build_metrics,event_impact_summary,rank_feeders


def run_transient_simulation(baseline: pd.DataFrame, events, cfg):
    event_df, attenuation=build_attenuation(baseline,events,cfg.cloud_model["intensity_parameters"],cfg.timezone,cfg.cloud_model.get("overlap_mode","multiplicative"))
    df=baseline.merge(attenuation[["timestamp","feeder_id","cloud_attenuation_factor","active_event_count"]],on=["timestamp","feeder_id"],how="left",validate="many_to_one")
    df["cloud_attenuation_factor"]=df.cloud_attenuation_factor.fillna(1.0)
    df["active_event_count"]=df.active_event_count.fillna(0).astype(int)
    df=calculate_injection(df,cfg.balance_tolerance_kw)
    metrics=build_metrics(df,events,["feeder_id","pv_scenario_kwp","consumption_scenario"])
    impacts=event_impact_summary(df,event_df,events)
    ranking=rank_feeders(metrics)
    return df,event_df,metrics,impacts,ranking
