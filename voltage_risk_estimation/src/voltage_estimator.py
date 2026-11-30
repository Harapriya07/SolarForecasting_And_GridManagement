from __future__ import annotations
import pandas as pd
from .electrical_model import propagate_feeder
from .risk_classifier import classify_pu

def estimate_timeseries(df, networks, cfg, thresholds, condition='cloud'):
    gen_col='cloud_adjusted_generation_kw' if condition=='cloud' else 'baseline_generation_kw'
    inj_col='cloud_net_injection_kw' if condition=='cloud' else 'baseline_net_injection_kw'
    rows=[]
    for r in df.itertuples(index=False):
        n=networks[str(r.feeder_id)]
        buses=propagate_feeder(n,float(r.consumption_kw),float(getattr(r,gen_col)),cfg.load_power_factor,cfg.pv_power_factor,cfg.pv_reactive_support_pu,cfg.source_voltage_pu)
        for bus,b in buses.items():
            vpu=b['voltage_pu']; rows.append({'timestamp':r.timestamp,'feeder_id':str(r.feeder_id),'bus_id':bus,'pv_scenario_kwp':float(r.pv_scenario_kwp),'consumption_scenario':str(r.consumption_scenario),'condition':condition,'load_kw':float(r.consumption_kw),'pv_generation_kw':float(getattr(r,gen_col)),'net_injection_kw':float(getattr(r,inj_col)),'p_downstream_kw':b['p_downstream_kw'],'q_downstream_kvar':b['q_downstream_kvar'],'voltage_v_ll':b['voltage_v'],'voltage_pu':vpu,'voltage_deviation_pct':(vpu-1)*100,'risk_classification':classify_pu(vpu, thresholds)})
    return pd.DataFrame(rows)
