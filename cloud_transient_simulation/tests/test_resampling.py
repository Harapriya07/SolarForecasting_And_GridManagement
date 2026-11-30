import pandas as pd
import numpy as np
from src.time_resampling import resample_hourly_power

def base():
    ts=pd.date_range("2025-01-01",periods=2,freq="h",tz="Asia/Kolkata")
    return pd.DataFrame({"timestamp":ts,"feeder_id":["FDR-01"]*2,"pv_scenario_kwp":[1.,1.],"consumption_scenario":["LOW"]*2,"generation_kwh":[0.,6.]})

def test_hourly_to_five_minute():
    x=resample_hourly_power(base(),"generation_kwh","baseline_generation_kw",5)
    assert len(x)==24
    assert np.isclose(x.baseline_generation_kw.iloc[0],0)
    assert np.isclose(x.baseline_generation_kw.iloc[6],3)

def test_nonnegative_interpolation():
    x=resample_hourly_power(base(),"generation_kwh","baseline_generation_kw",5)
    assert (x.baseline_generation_kw>=0).all()
