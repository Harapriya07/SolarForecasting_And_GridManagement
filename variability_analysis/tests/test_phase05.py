import pandas as pd
import pytest
from src.analysis import load_and_validate, analyze

def test_ramp_rate_and_first_observation(sample,cfg):
    m,r,e,p,c,recs=analyze(sample,cfg)
    g=r[(r.pv_capacity_kw==1)&(r.consumption_scenario=="LOW")].sort_values("timestamp")
    assert pd.isna(g.iloc[0].ramp_rate_kw_per_hour)
    assert g.iloc[1].ramp_rate_kw_per_hour == pytest.approx(.3)

def test_nine_scenarios(sample,cfg):
    out=analyze(sample,cfg)
    assert len(out[0])==9

def test_negative_and_positive_events(sample,cfg):
    m,r,e,p,c,recs=analyze(sample,cfg)
    assert len(e)>0
    assert "ramp_rate_kw_per_hour" in e

def test_duplicate_rejected(sample,tmp_path):
    p=tmp_path/"x.csv"; pd.concat([sample,sample.iloc[[0]]]).to_csv(p,index=False)
    with pytest.raises(ValueError,match="Duplicate"):
        load_and_validate(p)

def test_irregular_timestamp_rejected(sample,tmp_path):
    sample.loc[(sample.pv_capacity_kw==1)&(sample.consumption_scenario=="LOW"),"timestamp"] = [
        "2026-01-01T00:00:00Z","2026-01-01T01:00:00Z","2026-01-01T03:00:00Z","2026-01-01T04:00:00Z"]
    p=tmp_path/"x.csv"; sample.to_csv(p,index=False)
    with pytest.raises(ValueError,match="Irregular"):
        load_and_validate(p)

def test_missing_column_rejected(sample,tmp_path):
    p=tmp_path/"x.csv"; sample.drop(columns=["net_grid_injection_kw"]).to_csv(p,index=False)
    with pytest.raises(ValueError,match="Missing required"):
        load_and_validate(p)

def test_net_injection_reconciliation(sample,tmp_path):
    sample.loc[0,"net_grid_injection_kw"] += 1
    p=tmp_path/"x.csv"; sample.to_csv(p,index=False)
    with pytest.raises(ValueError,match="does not equal"):
        load_and_validate(p)

def test_recommendations_advisory(sample,cfg):
    recs=analyze(sample,cfg)[-1]
    assert len(recs)>0
    assert recs.advisory_only.all()
