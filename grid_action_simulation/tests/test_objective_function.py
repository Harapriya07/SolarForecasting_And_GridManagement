from types import SimpleNamespace
from src.objective_function import score_candidate

def test_score_normalized():
    a=SimpleNamespace(parameters={"curtailment_pct":0,"battery_power_kw":0},components=())
    s,terms=score_candidate(1,1,0,0,a,0.5,0.5,{"voltage_deviation":1,"voltage_risk":1,"excess_export":1,"excess_import":1,"pv_curtailment":1,"battery_throughput":1,"battery_degradation":1,"action_complexity":1},{"normal_min_pu":0.97,"normal_max_pu":1.03,"critical_min_pu":0.9,"critical_max_pu":1.1})
    assert 0 <= s <= 1 and all(0 <= v <= 1 for v in terms.values())
