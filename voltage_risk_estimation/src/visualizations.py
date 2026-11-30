from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
NOTE='Assumption-driven voltage-risk simulation — not measured grid telemetry.'

def _save(fig,path):
    fig.text(0.5,0.01,NOTE,ha='center',fontsize=8); fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig(path,dpi=160); plt.close(fig)

def make_plots(v,metrics_df,sens,out,impacts=None):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    for fid,g in v[v.condition=='cloud'].groupby('feeder_id'):
        gg=g.groupby('bus_id').voltage_pu.mean().reset_index(); fig,ax=plt.subplots(figsize=(8,4.5)); ax.plot(gg.bus_id,gg.voltage_pu,marker='o'); ax.axhline(1.0,linestyle='--'); ax.set_title(f'Estimated voltage profile — {fid}'); ax.set_xlabel('Downstream bus'); ax.set_ylabel('Voltage (p.u.)'); _save(fig,out/f'voltage_profile_{fid}.png')
    pick=v[(v.feeder_id==v.feeder_id.iloc[0])&(v.pv_scenario_kwp==v.pv_scenario_kwp.iloc[0])&(v.consumption_scenario==v.consumption_scenario.iloc[0])&(v.bus_id==v.bus_id.max())]
    fig,ax=plt.subplots(figsize=(10,4.5));
    for cond,g in pick.groupby('condition'): ax.plot(g.timestamp,g.voltage_pu,label=cond)
    ax.set_title('Baseline versus cloud-adjusted voltage'); ax.set_xlabel('Timestamp'); ax.set_ylabel('Voltage (p.u.)'); ax.legend(); fig.autofmt_xdate(); _save(fig,out/'baseline_vs_cloud_voltage_timeseries.png')
    counts=v.groupby(['condition','risk_classification']).size().unstack(fill_value=0); fig,ax=plt.subplots(figsize=(9,4.5)); counts.plot(kind='bar',ax=ax); ax.set_title('Voltage-risk classification distribution'); ax.set_xlabel('Condition'); ax.set_ylabel('Intervals'); ax.legend(title='Risk'); _save(fig,out/'voltage_risk_classification_distribution.png')
    m=metrics_df[metrics_df.condition=='cloud']; mm=m.groupby('feeder_id').min_voltage_pu.min().sort_values(); fig,ax=plt.subplots(figsize=(8,4.5)); mm.plot(kind='bar',ax=ax); ax.axhline(1.0,linestyle='--'); ax.set_title('Feeder-wise minimum estimated voltage'); ax.set_xlabel('Feeder'); ax.set_ylabel('Minimum voltage (p.u.)'); _save(fig,out/'feeder_minimum_voltage.png')
    mx=m.groupby('feeder_id').max_voltage_pu.max().sort_values(ascending=False); fig,ax=plt.subplots(figsize=(8,4.5)); mx.plot(kind='bar',ax=ax); ax.axhline(1.0,linestyle='--'); ax.set_title('Feeder-wise maximum estimated voltage'); ax.set_xlabel('Feeder'); ax.set_ylabel('Maximum voltage (p.u.)'); _save(fig,out/'feeder_maximum_voltage.png')
    if sens.empty: return
    s=sens[sens.sensitivity_type.isin(['R_MULT','X_MULT'])].groupby(['sensitivity_type','sensitivity_value']).mean(numeric_only=True).reset_index(); fig,ax=plt.subplots(figsize=(8,4.5));
    for typ,g in s.groupby('sensitivity_type'): ax.plot(g.sensitivity_value,g.mean_voltage_pu,marker='o',label=typ)
    ax.set_title('Voltage sensitivity to line resistance and reactance'); ax.set_xlabel('Multiplier'); ax.set_ylabel('Mean voltage (p.u.)'); ax.legend(); _save(fig,out/'voltage_sensitivity_r_x.png')
    s2=sens[sens.sensitivity_type=='PV_MULT'].groupby('sensitivity_value').mean(numeric_only=True); fig,ax=plt.subplots(figsize=(8,4.5)); ax.plot(s2.index,s2.mean_voltage_pu,marker='o'); ax.set_title('Voltage risk versus PV penetration'); ax.set_xlabel('PV generation multiplier'); ax.set_ylabel('Mean voltage (p.u.)'); _save(fig,out/'voltage_risk_vs_pv_penetration.png')
    s3=sens[sens.sensitivity_type=='LOAD_PF'].groupby('sensitivity_value').mean(numeric_only=True); fig,ax=plt.subplots(figsize=(8,4.5)); ax.plot(s3.index,s3.mean_voltage_pu,marker='o'); ax.set_title('Voltage profile across load power factors'); ax.set_xlabel('Load power factor'); ax.set_ylabel('Mean voltage (p.u.)'); _save(fig,out/'voltage_vs_load_power_factor.png')
    # Cloud event voltage impact: use actual cloud/baseline data if available in metrics comparison.
    if impacts is not None and not impacts.empty:
        ee=impacts.groupby('event_id').voltage_change_pu.mean().sort_values(); fig,ax=plt.subplots(figsize=(9,4.5)); ee.plot(kind='barh',ax=ax); ax.axvline(0,linestyle='--'); ax.set_title('Estimated voltage deviation during simulated cloud events'); ax.set_xlabel('Cloud minus baseline voltage (p.u.)'); ax.set_ylabel('Event ID'); _save(fig,out/'cloud_event_voltage_deviation.png')
    else:
        cmp=metrics_df.pivot_table(index=['feeder_id','pv_scenario_kwp','consumption_scenario'],columns='condition',values='mean_voltage_pu',aggfunc='first').dropna(); cmp['delta']=cmp['cloud']-cmp['baseline']; fig,ax=plt.subplots(figsize=(9,4.5)); cmp['delta'].groupby(level=0).mean().plot(kind='bar',ax=ax); ax.axhline(0,linestyle='--'); ax.set_title('Mean voltage change: cloud minus baseline'); ax.set_xlabel('Feeder'); ax.set_ylabel('Voltage change (p.u.)'); _save(fig,out/'cloud_event_voltage_deviation.png')
