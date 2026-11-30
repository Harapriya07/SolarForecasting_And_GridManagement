import pandas as pd
import pytest
@pytest.fixture
def sample():
    rows=[]
    for cap in [1,5,10]:
        for scen,load in [("LOW",.2),("MEDIUM",.5),("HIGH",.8)]:
            for i,pv in enumerate([.1,.4,1.2,.3]):
                rows.append({"timestamp":pd.Timestamp("2026-01-01T00:00:00Z")+pd.Timedelta(hours=i),
                    "pv_generation_kw":pv*cap,"pv_capacity_kw":cap,"pv_capacity_scenario":f"{cap}_kWp",
                    "consumption_scenario":scen,"local_consumption_kw":load,
                    "net_grid_injection_kw":pv*cap-load,"interval_hours":1,
                    "injection_status":"EXPORT" if pv*cap>load else "IMPORT",
                    "consumption_data_type":"synthetic_assumption"})
    return pd.DataFrame(rows)
@pytest.fixture
def cfg():
    return {"ramp_rate_threshold_kw_per_hour":.5,"sudden_change_threshold_kw":.75,
        "large_absolute_ramp_threshold_kw_per_hour":.75,"classification_tolerance_kw":1e-6}
