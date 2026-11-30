import pandas as pd
from src.clean_data import clean_frame
from src.handle_missing_values import treat_missing
from src.handle_outliers import flag_outliers

CFG={'quality':{'physical_ranges':{'ghi_w_m2':[0,1600]},'outlier_iqr_multiplier':3}}

def test_exact_duplicate_removed_and_conflicting_duplicate_excluded():
    df=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T00:00Z','2026-01-01T00:00Z','2026-01-01T01:00Z']), 'ghi_w_m2':[10,10,20]})
    out,report=clean_frame(df)
    assert len(out)==2 and report['exact_duplicate_rows_removed']==1

def test_missing_values_are_not_imputed():
    df=pd.DataFrame({'ghi_w_m2':[1,None,3]})
    out,report=treat_missing(df)
    assert out.ghi_w_m2.isna().sum()==1 and report['method']=='no_imputation'

def test_physical_invalid_is_flagged_and_original_preserved():
    out,report=flag_outliers(pd.DataFrame({'ghi_w_m2':[10,1700]}),CFG)
    assert pd.isna(out.loc[1,'ghi_w_m2'])
    assert out.loc[1,'ghi_w_m2_physical_range_flag']
    assert out.loc[1,'ghi_w_m2_original_invalid']==1700
