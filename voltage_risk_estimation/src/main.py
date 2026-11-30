from __future__ import annotations
from pathlib import Path
import json, logging
import pandas as pd
from .config import load_config, load_thresholds
from .data_loader import load_phase09
from .network_model import load_network, registry
from .voltage_estimator import estimate_timeseries
from .risk_classifier import classify_pu
from .sensitivity_analysis import run_sensitivity
from .validation import validate_inputs, validate_voltage, build_report
from .visualizations import make_plots

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
ROOT=Path(__file__).resolve().parent.parent

def metrics(v: pd.DataFrame):
    rows=[]
    group=['feeder_id','pv_scenario_kwp','consumption_scenario','condition']
    for keys,g in v.groupby(group,dropna=False):
        g=g.sort_values('timestamp').drop_duplicates(['timestamp','bus_id'])
        vc=g.voltage_pu; dev=g.voltage_deviation_pct
        changes=g.groupby('bus_id')['voltage_pu'].diff()
        dt=g.groupby('bus_id')['timestamp'].diff().dt.total_seconds()/3600
        ramp=(changes/dt).abs()
        counts=g.risk_classification.value_counts(normalize=True)
        trans=g.groupby('bus_id')['risk_classification'].apply(lambda s:(s!=s.shift()).sum()-1).sum()
        imax=dev.idxmax(); imin=dev.idxmin()
        rows.append({'feeder_id':keys[0],'pv_scenario_kwp':keys[1],'consumption_scenario':keys[2],'condition':keys[3],'observations':len(g),'min_voltage_v_ll':g.voltage_v_ll.min(),'max_voltage_v_ll':g.voltage_v_ll.max(),'mean_voltage_v_ll':g.voltage_v_ll.mean(),'min_voltage_pu':vc.min(),'max_voltage_pu':vc.max(),'mean_voltage_pu':vc.mean(),'max_positive_deviation_pct':max(0,dev.max()),'max_negative_deviation_pct':min(0,dev.min()),'voltage_deviation_std_pct':dev.std(ddof=0),'normal_pct':counts.get('NORMAL',0)*100,'low_warning_pct':counts.get('LOW_VOLTAGE_WARNING',0)*100,'low_critical_pct':counts.get('LOW_VOLTAGE_CRITICAL',0)*100,'high_warning_pct':counts.get('HIGH_VOLTAGE_WARNING',0)*100,'high_critical_pct':counts.get('HIGH_VOLTAGE_CRITICAL',0)*100,'risk_category_transitions':int(trans),'max_five_minute_voltage_change_pu':changes.abs().max(),'max_abs_voltage_ramp_pu_per_hour':ramp.max(),'max_voltage_timestamp':str(g.loc[imax,'timestamp']),'max_voltage_bus':str(g.loc[imax,'bus_id']),'min_voltage_timestamp':str(g.loc[imin,'timestamp']),'min_voltage_bus':str(g.loc[imin,'bus_id'])})
    return pd.DataFrame(rows)

def event_impact(main, baseline_v, cloud_v, events):
    if events.empty: return pd.DataFrame()
    ev=events.copy(); cols={c.lower():c for c in ev.columns}
    idc=next((cols[k] for k in ['event_id','id'] if k in cols),None)
    startc=next((cols[k] for k in ['start_time','start_timestamp','start'] if k in cols),None)
    durc=next((cols[k] for k in ['duration_minutes','duration_min','duration'] if k in cols),None)
    fc=next((cols[k] for k in ['feeder_id','feeder_scope','feeder'] if k in cols),None)
    if not all([idc,startc,durc,fc]): return pd.DataFrame()
    raw_start=ev[startc].astype(str)
    parsed=pd.to_datetime(raw_start,errors='coerce')
    tz=main.timestamp.dt.tz
    if raw_start.str.match(r'^\d{1,2}:\d{2}(:\d{2})?$').all():
        base_date=main.timestamp.dt.date.min()
        parsed=pd.to_datetime(base_date.astype(str) if hasattr(base_date,'astype') else str(base_date)+' '+raw_start, errors='coerce')
    if parsed.dt.tz is None:
        parsed=parsed.dt.tz_localize(tz)
    else:
        parsed=parsed.dt.tz_convert(tz)
    ev[startc]=parsed
    rows=[]
    for er in ev.itertuples(index=False):
        eid=str(getattr(er,idc)); start=getattr(er,startc); dur=float(getattr(er,durc)); end=start+pd.Timedelta(minutes=dur); scope=str(getattr(er,fc))
        b=baseline_v[(baseline_v.timestamp>=start)&(baseline_v.timestamp<end)&((baseline_v.feeder_id==scope) | (scope in ['ALL','*']))] if scope not in ('ALL','*') else baseline_v[(baseline_v.timestamp>=start)&(baseline_v.timestamp<end)]
        c=cloud_v[(cloud_v.timestamp>=start)&(cloud_v.timestamp<end)&((cloud_v.feeder_id==scope) | (scope in ['ALL','*']))] if scope not in ('ALL','*') else cloud_v[(cloud_v.timestamp>=start)&(cloud_v.timestamp<end)]
        if b.empty or c.empty: continue
        keys=['timestamp','feeder_id','bus_id','pv_scenario_kwp','consumption_scenario']
        m=b.merge(c, on=keys, suffixes=('_baseline','_cloud'), validate='one_to_one')
        m['event_id']=eid; m['voltage_change_pu']=m.voltage_pu_cloud-m.voltage_pu_baseline; m['net_injection_change_kw']=m.net_injection_kw_cloud-m.net_injection_kw_baseline; m['risk_transition']=m.risk_classification_baseline+' -> '+m.risk_classification_cloud; m['risk_category_changed']=m.risk_classification_baseline!=m.risk_classification_cloud
        rows.append(m[['event_id','timestamp','feeder_id','bus_id','pv_scenario_kwp','consumption_scenario','voltage_pu_baseline','voltage_pu_cloud','voltage_change_pu','net_injection_kw_baseline','net_injection_kw_cloud','net_injection_change_kw','risk_classification_baseline','risk_classification_cloud','risk_transition','risk_category_changed']])
    return pd.concat(rows,ignore_index=True) if rows else pd.DataFrame()

def main():
    cfg=load_config(ROOT/'config'/'simulation_config.json'); thresholds=load_thresholds(ROOT/'config'/'voltage_thresholds.json')
    network_raw=json.loads((ROOT/'config'/'network_config.json').read_text(encoding='utf-8')); networks=load_network(network_raw)
    logging.info('Loading Phase 09 outputs from %s',cfg.phase09_output_dir)
    main_df,base_df,atten,events=load_phase09(cfg.phase09_output_dir,cfg.timezone)
    input_issues=validate_inputs(main_df,networks)
    if input_issues and cfg.strict_input_validation: raise ValueError(f'Phase 09 input validation failed: {input_issues}')
    base_v=estimate_timeseries(main_df,networks,cfg,thresholds,'baseline'); cloud_v=estimate_timeseries(main_df,networks,cfg,thresholds,'cloud')
    bv=validate_voltage(base_v); cv=validate_voltage(cloud_v)
    if (bv or cv) and cfg.strict_input_validation: raise ValueError(f'Voltage validation failed: baseline={bv}; cloud={cv}')
    allv=pd.concat([base_v,cloud_v],ignore_index=True)
    out=ROOT/'data'/'output'; out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(registry(networks)).to_csv(out/'network_configuration_registry.csv',index=False)
    allv.to_csv(out/'voltage_estimation_timeseries.csv',index=False)
    vm=metrics(allv); vm.to_csv(out/'voltage_risk_metrics.csv',index=False)
    evlog=allv[allv.risk_classification!='NORMAL'].copy(); evlog['event_type']='risk_interval'; evlog['risk_transition']='';
    for col in ['event_id']: evlog[col]=''
    transitions=allv.sort_values('timestamp').copy(); transitions['prev_risk']=transitions.groupby(['feeder_id','bus_id','pv_scenario_kwp','consumption_scenario','condition']).risk_classification.shift(); transitions=transitions[transitions.prev_risk.notna() & (transitions.prev_risk!=transitions.risk_classification)].copy(); transitions['event_type']='risk_category_transition'; transitions['event_id']=''; transitions['risk_transition']=transitions.prev_risk+' -> '+transitions.risk_classification
    risklog=pd.concat([evlog,transitions],ignore_index=True,sort=False); risklog.to_csv(out/'voltage_risk_event_log.csv',index=False)
    impacts=event_impact(main_df,base_v,cloud_v,events); impacts.to_csv(out/'cloud_voltage_impact.csv',index=False)
    comp=vm.pivot_table(index=['feeder_id','pv_scenario_kwp','consumption_scenario'],columns='condition',values=['min_voltage_pu','max_voltage_pu','mean_voltage_pu','high_critical_pct','low_critical_pct'],aggfunc='first').reset_index(); comp.columns=['_'.join([str(x) for x in c if str(x)!='']) for c in comp.columns]; comp.to_csv(out/'feeder_voltage_comparison.csv',index=False)
    sens=run_sensitivity(cloud_v,networks,{'sensitivity': cfg.sensitivity},cfg); sens=sens.head(cfg.max_sensitivity_rows); sens.to_csv(out/'voltage_sensitivity_results.csv',index=False)
    make_plots(allv, vm, sens, ROOT/'visualizations', impacts)
    report=build_report(input_issues,bv,cv,[]); (out/'voltage_validation_report.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
    meta={'run_timestamp':pd.Timestamp.now(tz=cfg.timezone).isoformat(),'input_files':[str(cfg.phase09_output_dir/'cloud_adjusted_injection_timeseries.csv'),str(cfg.phase09_output_dir/'baseline_high_resolution_timeseries.csv'),str(cfg.phase09_output_dir/'cloud_event_registry.csv')],'assumptions':{'network':'Five hypothetical balanced radial feeders; parameters are illustrative, not site measurements.','electrical_model':'Linearized three-phase DistFlow voltage approximation ΔV_LL=(R P + X Q)/V_LL with R/X as per-phase conductor impedances and total three-phase P/Q.','reactive_power':'Load Q=P tan(acos(pf)); PV is unity-PF unless configured otherwise.','thresholds':'Illustrative screening thresholds, not regulatory compliance limits.','telemetry':'Voltage outputs are estimates, not measured grid telemetry.'},'row_counts':{'input':len(main_df),'voltage':len(allv),'metrics':len(vm),'risk_log':len(risklog),'cloud_impact':len(impacts),'sensitivity':len(sens)},'validation':report}
    (out/'simulation_run_metadata.json').write_text(json.dumps(meta,indent=2,default=str),encoding='utf-8')
    logging.info('Phase 10 completed. Outputs: %s',out)
if __name__=='__main__': main()
