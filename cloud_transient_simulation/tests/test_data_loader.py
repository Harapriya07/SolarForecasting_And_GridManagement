import pandas as pd
import pytest
from pathlib import Path
from src.data_loader import load_phase08, combine_scenarios

def test_loader_requires_exact_columns(tmp_path):
    (tmp_path/"feeder_generation_timeseries.csv").write_text("timestamp,feeder_id,pv_scenario_kwp,generation_kwh\n2025-01-01 00:00:00,FDR-01,1,0\n")
    (tmp_path/"feeder_consumption_timeseries.csv").write_text("timestamp,feeder_id,consumption_scenario,consumption_kwh\n2025-01-01 00:00:00,FDR-01,LOW,1\n")
    g,c=load_phase08(tmp_path,"Asia/Kolkata")
    assert str(g.timestamp.iloc[0].tz) == "Asia/Kolkata"

def test_missing_phase08_file(tmp_path):
    with pytest.raises(FileNotFoundError): load_phase08(tmp_path,"Asia/Kolkata")

def test_scenario_combination_is_intentional_cartesian():
    ts=pd.Timestamp("2025-01-01",tz="Asia/Kolkata")
    g=pd.DataFrame({"timestamp":[ts,ts],"feeder_id":["FDR-01"]*2,"pv_scenario_kwp":[1.,5.],"generation_kwh":[2.,10.]})
    c=pd.DataFrame({"timestamp":[ts,ts],"feeder_id":["FDR-01"]*2,"consumption_scenario":["LOW","HIGH"],"consumption_kwh":[4.,6.]})
    x=combine_scenarios(g,c,(1.,5.),("LOW","HIGH"))
    assert len(x)==4
