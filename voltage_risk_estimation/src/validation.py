from __future__ import annotations
import math
import pandas as pd

def validate_inputs(df, networks):
    issues=[]
    if df.empty: issues.append('empty_input')
    if df['feeder_id'].isna().any(): issues.append('missing_feeder_id')
    unknown=set(df.feeder_id.astype(str))-set(networks)
    if unknown: issues.append(f'unknown_feeders:{sorted(unknown)}')
    keys=['timestamp','feeder_id','pv_scenario_kwp','consumption_scenario']
    if df.duplicated(keys).any(): issues.append('duplicate_input_scenarios')
    if df['timestamp'].isna().any(): issues.append('missing_timestamps')
    for c in ['baseline_generation_kw','cloud_adjusted_generation_kw','consumption_kw','baseline_net_injection_kw','cloud_net_injection_kw']:
        if c in df and not pd.to_numeric(df[c],errors='coerce').notna().all(): issues.append(f'non_numeric:{c}')
    if not df[['baseline_generation_kw','cloud_adjusted_generation_kw','consumption_kw']].ge(0).all().all(): issues.append('negative_generation_or_load')
    if not df['cloud_net_injection_kw'].sub(df['cloud_adjusted_generation_kw']-df['consumption_kw']).abs().le(1e-6).all(): issues.append('cloud_injection_math')
    return issues

def validate_voltage(v):
    issues=[]
    if v.empty: issues.append('empty_voltage_output')
    if not v['voltage_pu'].map(math.isfinite).all(): issues.append('non_finite_voltage')
    if (v['voltage_pu']<=0).any(): issues.append('non_positive_voltage')
    if not v['voltage_deviation_pct'].sub((v['voltage_pu']-1)*100).abs().le(1e-9).all(): issues.append('pu_deviation_math')
    valid={'NORMAL','LOW_VOLTAGE_WARNING','LOW_VOLTAGE_CRITICAL','HIGH_VOLTAGE_WARNING','HIGH_VOLTAGE_CRITICAL'}
    if not set(v['risk_classification']).issubset(valid): issues.append('invalid_risk_classification')
    keys=['timestamp','feeder_id','bus_id','pv_scenario_kwp','consumption_scenario','condition']
    if v.duplicated(keys).any(): issues.append('duplicate_voltage_records')
    return issues

def build_report(input_issues, baseline_issues, cloud_issues, sensitivity_issues):
    return {'passed':not any((input_issues,baseline_issues,cloud_issues,sensitivity_issues)), 'input_issues':input_issues,'baseline_voltage_issues':baseline_issues,'cloud_voltage_issues':cloud_issues,'sensitivity_issues':sensitivity_issues}
