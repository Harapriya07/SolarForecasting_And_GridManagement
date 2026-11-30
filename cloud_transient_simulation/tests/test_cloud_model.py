import pandas as pd
import numpy as np
from src.config import CloudEvent
from src.cloud_model import event_factor

def test_cloud_factor_bounds_and_peak():
    ts=pd.date_range("2025-01-01 09:00",periods=37,freq="5min",tz="Asia/Kolkata")
    e=CloudEvent("E","FDR-01","10:00",60,"HIGH",1)
    p={"HIGH":{"max_attenuation_pct":75,"arrival_minutes":20,"recovery_minutes":30}}
    a=event_factor(ts,e,p,"Asia/Kolkata")
    assert a.min()>=0 and a.max()<=1
    assert np.isclose(a.min(),0.25)

def test_zero_attenuation():
    ts=pd.date_range("2025-01-01 09:00",periods=5,freq="5min",tz="Asia/Kolkata")
    e=CloudEvent("E","FDR-01","09:00",10,"LOW",1)
    p={"LOW":{"max_attenuation_pct":0,"arrival_minutes":5,"recovery_minutes":5}}
    assert np.allclose(event_factor(ts,e,p,"Asia/Kolkata"),1)
