import pandas as pd
from src.condition_detector import detect_conditions

def test_condition_flags():
    d=pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":10,"consumption_scenario":"LOW","condition":"CLOUD","voltage_pu":1.06,"risk_classification":"HIGH_VOLTAGE_WARNING","net_injection_kw":5,"pv_generation_kw":10,"cloud_generation_drop_pct":20}])
    r=detect_conditions(d,{"high_export_threshold_kw":0,"high_import_threshold_kw":20,"cloud_drop_threshold_pct":15},{"normal_min_pu":0.97,"normal_max_pu":1.03})
    assert r.loc[0,"high_voltage_risk"] and r.loc[0,"cloud_generation_drop"]
    assert "HIGH_VOLTAGE_RISK" in r.loc[0,"operating_condition_flags"]
