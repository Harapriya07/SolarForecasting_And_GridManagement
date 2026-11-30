from __future__ import annotations
import numpy as np
import pandas as pd


def add_time_features(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    out = df.copy()
    if out.empty or 'timestamp_utc' not in out: return out
    local = out['timestamp_utc'].dt.tz_convert(cfg['project'].get('reporting_timezone','Asia/Kolkata'))
    out['hour_of_day'] = local.dt.hour
    out['day_of_year'] = local.dt.dayofyear
    out['month'] = local.dt.month
    out['day_of_week'] = local.dt.dayofweek
    out['is_weekend'] = (local.dt.dayofweek >= 5).astype('int8')
    if cfg.get('features',{}).get('create_cyclical',True):
        out['hour_sin'] = np.sin(2*np.pi*out['hour_of_day']/24)
        out['hour_cos'] = np.cos(2*np.pi*out['hour_of_day']/24)
        out['day_of_year_sin'] = np.sin(2*np.pi*out['day_of_year']/365.25)
        out['day_of_year_cos'] = np.cos(2*np.pi*out['day_of_year']/365.25)
    # Create lags only for a single unambiguous irradiance source. Shift is strictly backward in sorted time.
    ghi_cols = [c for c in out.columns if c == 'ghi_w_m2' or c.startswith('ghi_w_m2__')]
    if len(ghi_cols) == 1:
        col = ghi_cols[0]
        out = out.sort_values('timestamp_utc').reset_index(drop=True)
        for lag in cfg.get('features',{}).get('lag_hours',[1,2,3,24]):
            out[f'ghi_lag_{lag}h_w_m2'] = out[col].shift(int(lag))
        for window in cfg.get('features',{}).get('rolling_windows_hours',[3,6,24]):
            out[f'ghi_rolling_mean_{window}h_w_m2'] = out[col].shift(1).rolling(int(window), min_periods=cfg.get('features',{}).get('rolling_min_periods',1)).mean()
            out[f'ghi_rolling_std_{window}h_w2'] = out[col].shift(1).rolling(int(window), min_periods=2).std()
    return out
