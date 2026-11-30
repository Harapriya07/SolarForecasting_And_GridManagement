import pandas as pd
from src.validation import validate_voltage

def test_invalid_voltage_detected():
    d=pd.DataFrame([{'timestamp':pd.Timestamp('2024-01-01'),'feeder_id':'F','bus_id':'B','pv_scenario_kwp':1,'consumption_scenario':'LOW','condition':'cloud','voltage_pu':0,'voltage_deviation_pct':-100,'risk_classification':'NORMAL'}])
    assert 'non_positive_voltage' in validate_voltage(d)
