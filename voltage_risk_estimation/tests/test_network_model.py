import json
from pathlib import Path
import pytest
from src.network_model import load_network

def test_network_loads():
    raw=json.loads(Path('config/network_config.json').read_text())
    n=load_network(raw); assert set(n)=={'FDR-01','FDR-02','FDR-03','FDR-04','FDR-05'}
    assert len(n['FDR-01'].segments)==4

def test_invalid_length_rejected():
    raw={'model':{'nominal_voltage_kv_ll':11,'source_voltage_pu':1,'source_impedance_ohm':{'r':0,'x':0},'phases':3},'feeders':{'F':{'segments':[{'from_bus':'SRC','to_bus':'B1','length_km':-1,'r_ohm_per_km':1,'x_ohm_per_km':1}], 'bus_allocation':{'B1':{'load_fraction':1,'pv_fraction':1}}}}}
    with pytest.raises(ValueError): load_network(raw)
