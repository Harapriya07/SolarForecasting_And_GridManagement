import pandas as pd
from src.injection_engine import calculate_injection,classify

def test_status_and_math():
    x=pd.DataFrame({"baseline_generation_kw":[10.,5.,0.],"consumption_kw":[5.,5.,5.],"cloud_attenuation_factor":[1.,.5,1.]})
    y=calculate_injection(x,.05)
    assert list(y.baseline_status)==["EXPORT","BALANCED","IMPORT"]
    assert list(y.cloud_status)==["EXPORT","IMPORT","IMPORT"]
    assert list(y.cloud_net_injection_kw)==[5.,-2.5,-5.]

def test_balance_tolerance():
    assert classify(pd.Series([.01,-.01,.1]),.05).tolist()==["BALANCED","BALANCED","EXPORT"]
