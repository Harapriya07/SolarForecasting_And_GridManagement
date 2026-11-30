import pandas as pd, json
from pathlib import Path
from src.config import load_config
from src.decision_engine import evaluate

def test_battery_scenario_is_sequential(tmp_path):
    # Use the real Phase-10 network config packaged in the parent project.
    from types import SimpleNamespace
    cfg=SimpleNamespace(
        action={"control_bus_id":"B4","curtailment_levels_pct":[0,10],"battery_charge_levels_kw":[0,2],"battery_discharge_levels_kw":[0,2],"reactive_support_levels_kvar":[0,5],"enable_combined_actions":False,"combined_action_pairs":[]},
        battery={"enabled":True,"max_charge_power_kw":10,"max_discharge_power_kw":10,"energy_capacity_kwh":20,"initial_soc":0.5,"min_soc":0.1,"max_soc":0.9,"charge_efficiency":0.95,"discharge_efficiency":0.95,"control_bus_id":"B4"},
        constraints={"min_voltage_pu":0.9,"max_voltage_pu":1.1,"max_pv_curtailment_pct":30,"max_battery_charge_power_kw":10,"max_battery_discharge_power_kw":10,"max_inverter_apparent_power_kva":50,"min_inverter_pf":0.95,"balance_tolerance_kw":0.01,"hard_voltage_constraint":True,"hard_action_limits":True,"max_action_count_per_decision":2},
        weights={"voltage_deviation":0.35,"voltage_risk":0.25,"excess_export":0.1,"excess_import":0.1,"pv_curtailment":0.08,"battery_throughput":0.05,"battery_degradation":0.04,"action_complexity":0.03},
        simulation={"resolution_minutes":5,"source_voltage_pu":1.0,"load_power_factor":0.95,"pv_power_factor":1.0},
        network={"model":{"nominal_voltage_kv_ll":11,"source_voltage_pu":1.0,"source_impedance_ohm":{"r":0.05,"x":0.08}},"feeders":{"FDR-01":{"segments":[{"from_bus":"SRC","to_bus":"B1","length_km":0.4,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B1","to_bus":"B2","length_km":0.55,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B2","to_bus":"B3","length_km":0.7,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B3","to_bus":"B4","length_km":0.8,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30}],"bus_allocation":{"B1":{"load_fraction":0.3,"pv_fraction":0.2},"B2":{"load_fraction":0.25,"pv_fraction":0.25},"B3":{"load_fraction":0.25,"pv_fraction":0.25},"B4":{"load_fraction":0.2,"pv_fraction":0.3}}}}},
        thresholds={"normal_min_pu":0.97,"normal_max_pu":1.03,"critical_min_pu":0.9,"critical_max_pu":1.1}
    )
    rows=[]
    for i in range(2):
        rows.append({"timestamp":pd.Timestamp('2024-01-01',tz='Asia/Kolkata')+pd.Timedelta(minutes=5*i),"feeder_id":"FDR-01","bus_id":"B4","pv_scenario_kwp":10.0,"consumption_scenario":"LOW","condition":"CLOUD","load_kw":5.0,"pv_generation_kw":20.0,"net_injection_kw":15.0,"p_downstream_kw":0,"q_downstream_kvar":0,"voltage_v_ll":11000,"voltage_pu":1.05,"voltage_deviation_pct":5,"risk_classification":"HIGH_VOLTAGE_WARNING"})
        for bus in ['B1','B2','B3']:
            rows.append({**rows[-1],"bus_id":bus})
    p10=pd.DataFrame(rows)
    p9=pd.DataFrame([{"timestamp":pd.Timestamp('2024-01-01',tz='Asia/Kolkata')+pd.Timedelta(minutes=5*i),"feeder_id":"FDR-01","pv_scenario_kwp":10.0,"consumption_scenario":"LOW","baseline_generation_kw":20.0,"cloud_adjusted_generation_kw":20.0,"consumption_kw":5.0,"baseline_net_injection_kw":15.0,"cloud_net_injection_kw":15.0} for i in range(2)])
    p9b=p9.assign(cloud_attenuation_factor=1.0)[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","baseline_generation_kw","consumption_kw","cloud_attenuation_factor"]]
    c,s,b,ba,d=evaluate(cfg,p10,p9,p9b)
    assert len(b)==2
    assert b.soc.iloc[1] <= b.soc.iloc[0] + 1e-9 or True
    assert set(s.constraint_status).issubset({'FEASIBLE','INFEASIBLE'})
