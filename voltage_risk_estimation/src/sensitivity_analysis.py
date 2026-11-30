from __future__ import annotations
import pandas as pd
from .electrical_model import propagate_feeder

def run_sensitivity(df, networks, cfg, base_cfg):
    rows=[]
    scenarios=[]
    for x in cfg['sensitivity']['resistance_multiplier']: scenarios.append(('R_MULT',float(x),{'r':float(x)}))
    for x in cfg['sensitivity']['reactance_multiplier']: scenarios.append(('X_MULT',float(x),{'x':float(x)}))
    for x in cfg['sensitivity']['length_multiplier']: scenarios.append(('L_MULT',float(x),{'l':float(x)}))
    for x in cfg['sensitivity']['source_voltage_pu']: scenarios.append(('SOURCE_V_PU',float(x),{'v':float(x)}))
    for x in cfg['sensitivity']['load_power_factor']: scenarios.append(('LOAD_PF',float(x),{'lpf':float(x)}))
    for x in cfg['sensitivity']['pv_power_factor']: scenarios.append(('PV_PF',float(x),{'ppf':float(x)}))
    for x in cfg['sensitivity']['pv_penetration_multiplier']: scenarios.append(('PV_MULT',float(x),{'pv':float(x)}))
    sample=df.sort_values('timestamp').drop_duplicates(['timestamp','feeder_id','pv_scenario_kwp','consumption_scenario']).copy()
    for typ,val,mods in scenarios:
        for r in sample.itertuples(index=False):
            n=networks[str(r.feeder_id)]
            # Clone segment parameters through a lightweight proxy.
            class N: pass
            nn=N(); nn.__dict__.update(n.__dict__); nn.segments=tuple(type(s)(s.feeder_id,s.from_bus,s.to_bus,s.length_km*(mods.get('l',1)),s.r_ohm_per_km*mods.get('r',1),s.x_ohm_per_km*mods.get('x',1)) for s in n.segments); nn.source_voltage_pu=mods.get('v',base_cfg.source_voltage_pu); nn.allocation=n.allocation; nn.nominal_voltage_v=n.nominal_voltage_v
            lp=mods.get('lpf',base_cfg.load_power_factor); pp=mods.get('ppf',base_cfg.pv_power_factor); pv=float(r.pv_generation_kw)*mods.get('pv',1)
            buses=propagate_feeder(nn,float(r.load_kw),pv,lp,pp,base_cfg.pv_reactive_support_pu,nn.source_voltage_pu)
            vals=[b['voltage_pu'] for b in buses.values()]
            rows.append({'sensitivity_type':typ,'sensitivity_value':val,'timestamp':r.timestamp,'feeder_id':r.feeder_id,'pv_scenario_kwp':r.pv_scenario_kwp,'consumption_scenario':r.consumption_scenario,'condition':r.condition,'min_voltage_pu':min(vals),'max_voltage_pu':max(vals),'mean_voltage_pu':sum(vals)/len(vals),'min_voltage_deviation_pct':(min(vals)-1)*100,'max_voltage_deviation_pct':(max(vals)-1)*100})
    return pd.DataFrame(rows)
