import pandas as pd
import numpy as np
from types import SimpleNamespace
from src.config import CloudEvent
from src.transient_engine import run_transient_simulation

def cfg():
    return SimpleNamespace(timezone="Asia/Kolkata",balance_tolerance_kw=.05,cloud_model={"intensity_parameters":{"LOW":{"max_attenuation_pct":50,"arrival_minutes":5,"recovery_minutes":5}},"overlap_mode":"multiplicative"})

def test_cloud_reduces_generation():
    ts=pd.date_range("2025-01-01 09:00",periods=13,freq="5min",tz="Asia/Kolkata")
    b=pd.DataFrame({"timestamp":ts,"feeder_id":"FDR-01","pv_scenario_kwp":1.,"consumption_scenario":"LOW","baseline_generation_kw":10.,"consumption_kw":5.})
    df,*_=run_transient_simulation(b,[CloudEvent("E","FDR-01","09:20",20,"LOW",1)],cfg())
    assert df.cloud_adjusted_generation_kw.min()<10
    assert (df.generation_reduction_kw>=0).all()

def test_no_event_preserves_generation():
    ts=pd.date_range("2025-01-01 09:00",periods=3,freq="5min",tz="Asia/Kolkata")
    b=pd.DataFrame({"timestamp":ts,"feeder_id":"FDR-01","pv_scenario_kwp":1.,"consumption_scenario":"LOW","baseline_generation_kw":10.,"consumption_kw":5.})
    df,*_=run_transient_simulation(b,[],cfg())
    assert np.allclose(df.cloud_adjusted_generation_kw,10)
