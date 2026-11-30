import pandas as pd
from src.validation import validate_outputs

def test_validation_detects_duplicate_selected():
    c=pd.DataFrame([{"timestamp":"t","feeder_id":"F","pv_scenario_kwp":1,"consumption_scenario":"L","operating_condition":"BASELINE","action_id":"A","constraint_status":"FEASIBLE","feasible":True,"pv_after_kw":1,"objective_score":0,"after_min_voltage_pu":1,"after_max_voltage_pu":1}])
    s=pd.DataFrame([{"timestamp":"t","feeder_id":"F","pv_scenario_kwp":1,"consumption_scenario":"L","operating_condition":"BASELINE","action_id":"A","constraint_status":"FEASIBLE"},{"timestamp":"t","feeder_id":"F","pv_scenario_kwp":1,"consumption_scenario":"L","operating_condition":"BASELINE","action_id":"A","constraint_status":"FEASIBLE"}])
    b=pd.DataFrame(columns=['soc'])
    r=validate_outputs(c,s,b)
    assert not r['valid']
