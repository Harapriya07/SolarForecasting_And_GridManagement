import pandas as pd
from src.validation import validate_highres

def test_validation_catches_negative_and_bad_attenuation():
    x=pd.DataFrame({"timestamp":pd.to_datetime(["2025-01-01"],utc=True),"feeder_id":["FDR-01"],"pv_scenario_kwp":[1.],"consumption_scenario":["LOW"],"baseline_generation_kw":[-1.],"cloud_adjusted_generation_kw":[1.],"consumption_kw":[1.],"cloud_attenuation_factor":[1.2],"baseline_net_injection_kw":[-2.],"cloud_net_injection_kw":[0.],"baseline_status":["IMPORT"],"cloud_status":["BALANCED"]})
    v=validate_highres(x,{"FDR-01":1})
    assert v["negative_generation"] and v["attenuation_out_of_bounds"] and not v["passed"]

def test_validation_passes_clean():
    x=pd.DataFrame({"timestamp":pd.to_datetime(["2025-01-01"],utc=True),"feeder_id":["FDR-01"],"pv_scenario_kwp":[1.],"consumption_scenario":["LOW"],"baseline_generation_kw":[1.],"cloud_adjusted_generation_kw":[.5],"consumption_kw":[1.],"cloud_attenuation_factor":[.5],"baseline_net_injection_kw":[0.],"cloud_net_injection_kw":[-.5],"baseline_status":["BALANCED"],"cloud_status":["IMPORT"]})
    v=validate_highres(x,{"FDR-01":1})
    assert v["passed"]


def test_duplicate_detection():
    x=pd.DataFrame({"timestamp":pd.to_datetime(["2025-01-01","2025-01-01"],utc=True),"feeder_id":["FDR-01","FDR-01"],"pv_scenario_kwp":[1.,1.],"consumption_scenario":["LOW","LOW"],"baseline_generation_kw":[1.,1.],"cloud_adjusted_generation_kw":[1.,1.],"consumption_kw":[1.,1.],"cloud_attenuation_factor":[1.,1.],"baseline_net_injection_kw":[0.,0.],"cloud_net_injection_kw":[0.,0.],"baseline_status":["BALANCED","BALANCED"],"cloud_status":["BALANCED","BALANCED"]})
    assert validate_highres(x,{"FDR-01":1})["duplicate_scenario_rows"]
