import json
from pathlib import Path
import pandas as pd
from src.config import SimulationConfig
from src.network_model import load_network
from src.sensitivity_analysis import run_sensitivity

def test_sensitivity_changes_with_resistance():
    raw=json.loads(Path('config/network_config.json').read_text()); nets=load_network(raw)
    cfg=SimulationConfig(Path('.'),Path('.'),'Asia/Kolkata',1,.95,1,0,5,True,{'resistance_multiplier':[.8,1,1.2],'reactance_multiplier':[1],'length_multiplier':[1],'source_voltage_pu':[1],'load_power_factor':[.95],'pv_power_factor':[1],'pv_penetration_multiplier':[1]},100)
    t=pd.Timestamp('2024-01-01',tz='Asia/Kolkata')
    d=pd.DataFrame([{'timestamp':t,'feeder_id':'FDR-01','bus_id':'B1','pv_scenario_kwp':1,'consumption_scenario':'LOW','condition':'cloud','load_kw':100,'pv_generation_kw':20}])
    out=run_sensitivity(d,nets,{'sensitivity':cfg.sensitivity,'max_sensitivity_rows':100},cfg)
    r=out[out.sensitivity_type=='R_MULT']; assert r.min_voltage_pu.nunique()>1
