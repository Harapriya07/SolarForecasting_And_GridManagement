
import os
from pathlib import Path
import pandas as pd
import pytest

@pytest.fixture()
def phase_root(tmp_path, monkeypatch):
    root = tmp_path
    files = {
        "phase_08_feeder_aggregation/data/output/feeder_generation_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"generation_kwh":0.5}]),
        "phase_08_feeder_aggregation/data/output/feeder_consumption_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","consumption_scenario":"HIGH","consumption_kwh":0.8}]),
        "phase_08_feeder_aggregation/data/output/feeder_injection_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","generation_kwh":0.5,"consumption_kwh":0.8,"net_injection_kw":-0.3,"status":"IMPORT"}]),
        "phase_08_feeder_aggregation/data/output/feeder_variability_metrics.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","max_absolute_ramp_rate_kw_per_hour":1.2}]),
        "phase_08_feeder_aggregation/data/output/feeder_status_summary.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","status":"IMPORT","interval_count":1}]),
        "phase_09_cloud_transient_simulation/data/output/cloud_adjusted_injection_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","cloud_net_injection_kw":-0.4}]),
        "phase_09_cloud_transient_simulation/data/output/cloud_event_registry.csv":
            pd.DataFrame([{"event_id":"C1","feeder_id":"FDR-01","start_timestamp":"2024-01-01T00:00:00","end_timestamp":"2024-01-01T00:05:00"}]),
        "phase_09_cloud_transient_simulation/data/output/cloud_event_impact_summary.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","generation_reduction_kw":0.1}]),
        "phase_09_cloud_transient_simulation/data/output/cloud_transient_variability_metrics.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","max_absolute_ramp_rate_kw_per_hour":2.0}]),
        "phase_10_voltage_risk_estimation/data/output/voltage_estimation_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","voltage_pu":1.02,"risk_classification":"NORMAL"}]),
        "phase_10_voltage_risk_estimation/data/output/voltage_risk_event_log.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","risk_classification":"NORMAL"}]),
        "phase_10_voltage_risk_estimation/data/output/voltage_risk_metrics.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","minimum_voltage_pu":1.02}]),
        "phase_10_voltage_risk_estimation/data/output/voltage_sensitivity_results.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","sensitivity":"baseline","minimum_voltage_pu":1.02}]),
        "phase_11_grid_action_simulation/data/output/candidate_action_evaluations.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","action":"NO_INTERVENTION","feasible":True,"objective_score":0.1}]),
        "phase_11_grid_action_simulation/data/output/selected_grid_actions.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","selected_action":"NO_INTERVENTION","objective_score":0.1}]),
        "phase_11_grid_action_simulation/data/output/action_impact_summary.csv":
            pd.DataFrame([{"feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","selected_action":"NO_INTERVENTION","count":1}]),
        "phase_11_grid_action_simulation/data/output/battery_soc_timeseries.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","soc":0.5}]),
        "phase_11_grid_action_simulation/data/output/action_constraint_violations.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","constraint":"test"}]),
        "phase_11_grid_action_simulation/data/output/detected_operating_conditions.csv":
            pd.DataFrame([{"timestamp":"2024-01-01T00:00:00","feeder_id":"FDR-01","pv_scenario_kwp":1,"consumption_scenario":"HIGH","condition":"NORMAL_OPERATION"}]),
    }
    for rel, df in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(p, index=False)
    monkeypatch.setenv("SOLARGRID_PHASE_ROOT", str(root))
    return root

def test_phase11_summary_and_filter(client, phase_root):
    r = client.get("/api/v1/grid-actions/summary?feeder_id=FDR-01&pv_capacity_kwp=1&consumption_scenario=HIGH")
    assert r.status_code == 200
    assert r.json()["data"]["selected_actions"][0]["selected_action"] == "NO_INTERVENTION"

def test_feeder_filter_and_limit(client, phase_root):
    r = client.get("/api/v1/feeders/injection?feeder_id=FDR-01&pv_capacity_kwp=1&consumption_scenario=HIGH&limit=1")
    assert r.status_code == 200
    assert r.json()["count"] == 1
    assert r.json()["rows"][0]["status"] == "IMPORT"

def test_missing_output_returns_service_unavailable(client, monkeypatch, tmp_path):
    monkeypatch.setenv("SOLARGRID_PHASE_ROOT", str(tmp_path))
    r = client.get("/api/v1/voltage/summary")
    assert r.status_code == 503
    assert "unavailable" in r.json()["detail"].lower()

def test_invalid_scenario_is_rejected(client, phase_root):
    r = client.get("/api/v1/feeders/injection?consumption_scenario=INVALID")
    assert r.status_code == 422
