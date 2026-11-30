import json
from pathlib import Path
import pandas as pd
from src.config import SimulationConfig, VoltageThresholds
from src.network_model import load_network
from src.voltage_estimator import estimate_timeseries

def test_voltage_propagation_export_raises_voltage():
    raw=json.loads(Path('config/network_config.json').read_text()); n=load_network(raw)
    cfg=SimulationConfig(Path('.'),Path('.'),'Asia/Kolkata',1,.95,1,0,5,True,{},100)
    t=pd.Timestamp('2024-01-01 00:00',tz='Asia/Kolkata')
    df=pd.DataFrame([{'timestamp':t,'feeder_id':'FDR-01','pv_scenario_kwp':1,'consumption_scenario':'LOW','baseline_generation_kw':100,'cloud_adjusted_generation_kw':100,'consumption_kw':10,'baseline_net_injection_kw':90,'cloud_net_injection_kw':90}])
    th=VoltageThresholds(.97,1.03,.95,1.05,.90,1.10)
    out=estimate_timeseries(df,n,cfg,th,'cloud')
    assert out.voltage_pu.max()>1.0
