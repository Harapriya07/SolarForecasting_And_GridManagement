from __future__ import annotations
from pathlib import Path
import pandas as pd

MAIN_FILE='cloud_adjusted_injection_timeseries.csv'
BASELINE_FILE='baseline_high_resolution_timeseries.csv'
ATTENUATION_FILE='cloud_attenuation_timeseries.csv'
EVENT_FILE='cloud_event_registry.csv'

REQUIRED_MAIN={'timestamp','feeder_id','pv_scenario_kwp','consumption_scenario','baseline_generation_kw','cloud_adjusted_generation_kw','consumption_kw','baseline_net_injection_kw','cloud_net_injection_kw'}
REQUIRED_BASE={'timestamp','feeder_id','pv_scenario_kwp','consumption_scenario','baseline_generation_kw','consumption_kw','cloud_attenuation_factor'}

def _read(path: Path, required: set[str]) -> pd.DataFrame:
    if not path.exists(): raise FileNotFoundError(f'Required Phase 09 input not found: {path}')
    df=pd.read_csv(path)
    missing=required-set(df.columns)
    if missing: raise ValueError(f'{path.name} missing columns: {sorted(missing)}')
    df['timestamp']=pd.to_datetime(df['timestamp'], errors='coerce')
    if df['timestamp'].isna().any(): raise ValueError(f'{path.name} contains invalid timestamps.')
    return df

def load_phase09(output_dir: Path, timezone: str):
    main=_read(output_dir/MAIN_FILE, REQUIRED_MAIN)
    base=_read(output_dir/BASELINE_FILE, REQUIRED_BASE)
    keys=['timestamp','feeder_id','pv_scenario_kwp','consumption_scenario']
    for d,name in ((main,'main'),(base,'baseline')):
        d['feeder_id']=d['feeder_id'].astype(str)
        if d.duplicated(keys).any(): raise ValueError(f'Duplicate scenario rows in Phase 09 {name} input.')
        if d[keys].isna().any().any(): raise ValueError(f'Missing scenario keys in Phase 09 {name} input.')
        if d['timestamp'].dt.tz is None: d['timestamp']=d['timestamp'].dt.tz_localize(timezone)
        else: d['timestamp']=d['timestamp'].dt.tz_convert(timezone)
    main_keys=set(map(tuple, main[keys].astype(str).to_numpy()))
    base_keys=set(map(tuple, base[keys].astype(str).to_numpy()))
    if main_keys != base_keys: raise ValueError('Baseline and cloud Phase 09 scenario keys do not match exactly.')
    if (main[['baseline_generation_kw','cloud_adjusted_generation_kw','consumption_kw']] < 0).any().any(): raise ValueError('Phase 09 contains negative generation/consumption values.')
    if not main['cloud_net_injection_kw'].sub(main['cloud_adjusted_generation_kw']-main['consumption_kw']).abs().le(1e-6).all(): raise ValueError('Phase 09 cloud injection arithmetic is inconsistent.')
    atten = pd.DataFrame()
    ap=output_dir/ATTENUATION_FILE
    if ap.exists():
        atten=pd.read_csv(ap)
        if 'timestamp' in atten.columns:
            atten['timestamp']=pd.to_datetime(atten['timestamp'],errors='coerce')
            if atten['timestamp'].dt.tz is None: atten['timestamp']=atten['timestamp'].dt.tz_localize(timezone)
            else: atten['timestamp']=atten['timestamp'].dt.tz_convert(timezone)
    events=pd.DataFrame()
    ep=output_dir/EVENT_FILE
    if ep.exists(): events=pd.read_csv(ep)
    return main, base, atten, events
