"""Cloud-adjusted generation and feeder injection calculations."""
from __future__ import annotations
import pandas as pd
import numpy as np


def classify(net: pd.Series, tolerance_kw: float) -> pd.Series:
    return np.select([net>tolerance_kw,net<-tolerance_kw],["EXPORT","IMPORT"],default="BALANCED")


def calculate_injection(df: pd.DataFrame, tolerance_kw: float) -> pd.DataFrame:
    out=df.copy()
    out["cloud_adjusted_generation_kw"]=out["baseline_generation_kw"]*out["cloud_attenuation_factor"]
    out["generation_reduction_kw"]=out["baseline_generation_kw"]-out["cloud_adjusted_generation_kw"]
    out["generation_reduction_pct"]=np.where(out.baseline_generation_kw>1e-12,100*out.generation_reduction_kw/out.baseline_generation_kw,0.0)
    out["baseline_net_injection_kw"]=out.baseline_generation_kw-out.consumption_kw
    out["cloud_net_injection_kw"]=out.cloud_adjusted_generation_kw-out.consumption_kw
    out["baseline_status"]=classify(out.baseline_net_injection_kw,tolerance_kw)
    out["cloud_status"]=classify(out.cloud_net_injection_kw,tolerance_kw)
    out["status_changed"]=out.baseline_status!=out.cloud_status
    return out
