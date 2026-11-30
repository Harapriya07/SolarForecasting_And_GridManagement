from types import SimpleNamespace
from src.constraint_checker import check_constraints

def test_voltage_hard_rejection():
    a=SimpleNamespace(parameters={"battery_power_kw":0,"curtailment_pct":0,"reactive_power_kvar":0})
    result={"voltage_pu":__import__('pandas').Series([0.88]),"pv_after_kw":5,"battery_energy_kwh":10}
    c=check_constraints(a,{},result,{"min_soc":0.1,"max_soc":0.9},{"min_voltage_pu":0.9,"max_voltage_pu":1.1,"max_pv_curtailment_pct":30,"max_battery_charge_power_kw":10,"max_battery_discharge_power_kw":10,"max_inverter_apparent_power_kva":15},0.5,0.5,5)
    assert c["status"]=="INFEASIBLE"
    assert any("voltage" in x.lower() for x in c["violations"])
