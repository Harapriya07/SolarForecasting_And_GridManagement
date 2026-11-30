import numpy as np
import pandas as pd
from src.feature_engineering import add_time_features
CFG={'project':{'reporting_timezone':'Asia/Kolkata'},'features':{'create_cyclical':True,'lag_hours':[1,2],'rolling_windows_hours':[2],'rolling_min_periods':1}}

def test_features_are_chronological_and_lags_use_only_past_values():
    df=pd.DataFrame({'timestamp_utc':pd.date_range('2026-01-01',periods=4,freq='h',tz='UTC'),'ghi_w_m2__source':[10,20,30,40]})
    out=add_time_features(df,CFG)
    assert out.timestamp_utc.is_monotonic_increasing
    assert pd.isna(out.loc[0,'ghi_lag_1h_w_m2'])
    assert out.loc[1,'ghi_lag_1h_w_m2']==10
    assert out.loc[2,'ghi_lag_2h_w_m2']==10
    assert out.loc[3,'ghi_rolling_mean_2h_w_m2']==25
    assert np.isclose(out.loc[0,'hour_sin'],np.sin(2*np.pi*5/24))

def test_feature_pipeline_does_not_create_generation_target():
    df=pd.DataFrame({'timestamp_utc':pd.date_range('2026-01-01',periods=2,freq='h',tz='UTC'),'ghi_w_m2__source':[10,20]})
    out=add_time_features(df,CFG)
    assert not any('generation' in c.lower() for c in out.columns)
