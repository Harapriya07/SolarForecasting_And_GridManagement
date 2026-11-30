from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest

from src.config import load_config, validate_config
from src.engine import aggregate_consumption, aggregate_generation, build_registry, calculate_injection, classify_status, select_reference_generation, variability_metrics

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config(ROOT / "config" / "feeder_config.json")


def tiny_reference():
    return pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=4, freq="h"), "generation": [0, 2.5, 5.0, 0], "reference_capacity_kwp": [5]*4})


def test_config_load_and_required_sections():
    assert len(CFG["feeders"]) == 5
    assert {f["feeder_id"] for f in CFG["feeders"]} == {"FDR-01", "FDR-02", "FDR-03", "FDR-04", "FDR-05"}


def test_invalid_capacity_config_rejected():
    bad = json.loads(json.dumps(CFG)); bad["feeders"][0]["capacity_distribution_kwp"][0] = 0
    with pytest.raises(ValueError): validate_config(bad)


def test_timestamp_parsing_and_capacity_normalization():
    ref = select_reference_generation(tiny_reference(), 5.0)
    assert list(ref["generation_per_kwp"]) == [0.0, 0.5, 1.0, 0.0]


def test_generation_capacity_scaling_and_zero_night():
    reg = pd.DataFrame([{"installation_id":"FDR-01-RT-001","feeder_id":"FDR-01","pv_capacity_kwp":2.0,"adoption_factor":1.0}])
    g = aggregate_generation(select_reference_generation(tiny_reference(), 5.0), reg, CFG)
    g5 = g[g.pv_scenario_kwp == 5.0]
    assert np.isclose(g5.loc[g5.timestamp == pd.Timestamp("2025-01-01 02:00"), "generation_kwh"].iloc[0], 2.0)
    assert np.isclose(g.loc[g.timestamp == pd.Timestamp("2025-01-01 00:00"), "generation_kwh"].iloc[0], 0.0)


def test_one_and_multiple_rooftops_registry():
    reg = build_registry(CFG)
    assert len(reg) == sum(f["rooftops"] for f in CFG["feeders"])
    assert reg["installation_id"].is_unique


def test_consumption_aggregation_scales_households_and_scenarios():
    ts = pd.Series(pd.date_range("2025-01-01", periods=24, freq="h"))
    c = aggregate_consumption(ts, CFG)
    assert set(c["consumption_scenario"]) == {"LOW", "MEDIUM", "HIGH"}
    med = c[(c.feeder_id == "FDR-01") & (c.consumption_scenario == "MEDIUM")]
    assert np.isclose(med["consumption_kwh"].sum(), 60 * 8.0)


def test_net_injection_and_status():
    g = pd.DataFrame({"timestamp":[pd.Timestamp("2025-01-01")]*1,"feeder_id":["FDR-01"],"pv_capacity_scenario_kwp":[1.0],"generation_kwh":[10.0]})
    c = pd.DataFrame({"timestamp":[pd.Timestamp("2025-01-01")],"feeder_id":["FDR-01"],"consumption_scenario":["MEDIUM"],"consumption_kwh":[8.0]})
    out = calculate_injection(g, c, CFG)
    med = out[out.consumption_scenario == "MEDIUM"].iloc[0]
    assert np.isclose(med.net_injection_kwh, 2.0)
    assert med.status == "EXPORT"
    assert list(classify_status(pd.Series([1.0, -1.0, 0.01]), 0.05)) == ["EXPORT", "IMPORT", "BALANCED"]


def test_ramp_rate_with_irregular_timestamp():
    g = pd.DataFrame({"timestamp":pd.to_datetime(["2025-01-01 00:00","2025-01-01 01:00","2025-01-01 03:00"]),"feeder_id":["FDR-01"]*3,"pv_capacity_scenario_kwp":[1.0]*3,"generation_kwh":[0,2,8]})
    c = pd.DataFrame({"timestamp":g.timestamp,"feeder_id":["FDR-01"]*3,"consumption_scenario":["MEDIUM"]*3,"consumption_kwh":[0,0,0]})
    m = variability_metrics(calculate_injection(g,c,CFG))
    assert np.isclose(m.iloc[0].maximum_absolute_ramp_rate_kwh_per_hour, 3.0)


def test_metrics_aggregation():
    ts = pd.date_range("2025-01-01", periods=3, freq="h")
    g = pd.DataFrame({"timestamp":ts,"feeder_id":["FDR-01"]*3,"pv_capacity_scenario_kwp":[1.0]*3,"generation_kwh":[0,1,2]})
    c = pd.DataFrame({"timestamp":ts,"feeder_id":["FDR-01"]*3,"consumption_scenario":["MEDIUM"]*3,"consumption_kwh":[1,1,1]})
    m = variability_metrics(calculate_injection(g,c,CFG))
    assert m.iloc[0].hourly_observations == 3
    med = m[m.consumption_scenario == "MEDIUM"].iloc[0]
    assert np.isclose(med.maximum_net_injection_kwh, 1.0)


def test_missing_timestamp_dropped_from_reference():
    raw = pd.DataFrame({"timestamp":["bad","2025-01-01"],"generation":[1,2],"reference_capacity_kwp":[5,5]})
    out = select_reference_generation(raw, 5)
    assert len(out) == 1
