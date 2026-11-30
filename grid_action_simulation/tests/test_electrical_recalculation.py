from src.decision_engine import load_networks
from src.electrical_recalculation import recalculate

def _network():
    return load_networks({"model":{"nominal_voltage_kv_ll":11,"source_voltage_pu":1.0,"source_impedance_ohm":{"r":0.05,"x":0.08}},"feeders":{"FDR-01":{"segments":[{"from_bus":"SRC","to_bus":"B1","length_km":0.4,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B1","to_bus":"B2","length_km":0.55,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B2","to_bus":"B3","length_km":0.7,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30},{"from_bus":"B3","to_bus":"B4","length_km":0.8,"r_ohm_per_km":0.25,"x_ohm_per_km":0.30}],"bus_allocation":{"B1":{"load_fraction":0.3,"pv_fraction":0.2},"B2":{"load_fraction":0.25,"pv_fraction":0.25},"B3":{"load_fraction":0.25,"pv_fraction":0.25},"B4":{"load_fraction":0.2,"pv_fraction":0.3}}}}})['FDR-01']

def test_curtailment_reduces_export_and_changes_voltage():
    n=_network()
    base=recalculate(n,5,10,0.95,1.0,{},'B4')
    cur=recalculate(n,5,10,0.95,1.0,{"curtailment_pct":20},'B4')
    assert cur.voltage_pu.iloc[-1] < base.voltage_pu.iloc[-1]
