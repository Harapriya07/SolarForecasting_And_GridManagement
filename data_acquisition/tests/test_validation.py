import pandas as pd
from src.validate_data import validate_frame
from src.standardize_data import standardize_frame

CFG={'project':{'source_timezone':'Asia/Kolkata','reporting_timezone':'Asia/Kolkata'},'column_aliases':{'timestamp':['time'],'ghi_w_m2':['shortwave_radiation']},'datasets':{'open_meteo':{'filename_contains':'open_meteo','timestamp_timezone':'Asia/Kolkata','classification':'reanalysis_model_derived','units':{'ghi_w_m2':'W/m2'}}},'quality':{'physical_ranges':{'ghi_w_m2':[0,1600]}}}

def test_standardize_parses_local_timestamp_to_utc():
    raw=pd.DataFrame({'time':['2026-01-01T05:30','2026-01-01T06:30'],'shortwave_radiation':[100,200]})
    out,meta=standardize_frame(raw,__import__('pathlib').Path('open_meteo.csv'),CFG)
    assert str(out.timestamp_utc.dt.tz)=='UTC'
    assert out.timestamp_utc.iloc[0]==pd.Timestamp('2026-01-01T00:00:00Z')
    assert out.ghi_w_m2.tolist()==[100,200]

def test_required_physical_ranges_are_reported():
    df=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T00:00Z']),'ghi_w_m2':[1700]})
    result=validate_frame(df,CFG)
    assert result['variables']['ghi_w_m2']['above_range']==1


def test_csv_data_loading(tmp_path):
    from src.inspect_data import load_source
    path=tmp_path/'weather.csv'
    path.write_text('time,temperature_2m\n2026-01-01T00:00,25\n',encoding='utf-8')
    loaded=load_source(path)
    assert loaded.iloc[0]['temperature_2m']==25


def test_sampling_interval_gaps_are_reported():
    df=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T00:00Z','2026-01-01T01:00Z','2026-01-01T03:00Z'])})
    result=validate_frame(df,CFG)
    assert result['sampling']['irregular_intervals']==1
