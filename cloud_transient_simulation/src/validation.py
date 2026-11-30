"""Scientific-integrity validation for Phase 09 outputs."""
from __future__ import annotations
import pandas as pd
import numpy as np


def validate_highres(df: pd.DataFrame, installed_capacity_by_feeder: dict[str,float]) -> dict:
    checks={}
    checks["missing_timestamps"]=bool(df.timestamp.isna().any())
    checks["negative_generation"]=bool((df.baseline_generation_kw< -1e-9).any() or (df.cloud_adjusted_generation_kw< -1e-9).any())
    checks["negative_consumption"]=bool((df.consumption_kw< -1e-9).any())
    checks["attenuation_out_of_bounds"]=bool(((df.cloud_attenuation_factor<-1e-9)|(df.cloud_attenuation_factor>1+1e-9)).any())
    checks["generation_above_capacity"]=bool(any((g.baseline_generation_kw>installed_capacity_by_feeder.get((f,float(pv)),np.inf)+1e-6).any() or (g.cloud_adjusted_generation_kw>installed_capacity_by_feeder.get((f,float(pv)),np.inf)+1e-6).any() for (f,pv),g in df.groupby(["feeder_id","pv_scenario_kwp"])))
    keys=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario"]
    checks["duplicate_scenario_rows"]=bool(df.duplicated(keys).any())
    checks["net_injection_math_error"]=bool((abs(df.baseline_net_injection_kw-(df.baseline_generation_kw-df.consumption_kw))>1e-6).any() or (abs(df.cloud_net_injection_kw-(df.cloud_adjusted_generation_kw-df.consumption_kw))>1e-6).any())
    checks["invalid_status"]=bool(~df.baseline_status.isin(["EXPORT","IMPORT","BALANCED"]).all() or ~df.cloud_status.isin(["EXPORT","IMPORT","BALANCED"]).all())
    checks["passed"]=not any(checks.values())
    return checks


def validate_events(event_df: pd.DataFrame) -> dict:
    checks={
      "negative_event_attenuation":bool((event_df.event_attenuation_factor<0).any()) if not event_df.empty else False,
      "event_attenuation_above_one":bool((event_df.event_attenuation_factor>1).any()) if not event_df.empty else False,
    }
    checks["passed"]=not any(checks.values())
    return checks
