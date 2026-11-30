import pandas as pd
import pytest
from src.data_validator import normalize_forecast, infer_interval_hours
from src.consumption_profiles import generate_consumption_profiles
from src.injection_calculator import calculate_injection
from src.injection_summary import build_summary

@pytest.fixture
def config():
    return {
        "classification": {"tolerance_kw": 1e-6},
        "consumption": {
            "data_type": "synthetic_assumption",
            "profile_name": "test_profile",
            "base_load_kw": {"low": 1.0, "medium": 2.0, "high": 3.0},
            "hourly_multipliers": {str(i): 1.0 for i in range(24)},
            "weekend_multiplier": 1.0,
            "weekday_multiplier": 1.0,
        }
    }

@pytest.fixture
def raw():
    return pd.DataFrame({
        "timestamp": ["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"],
        "pv_generation_kw": [2.0, 0.5],
        "pv_capacity_kw": [1.0, 1.0],
        "pv_capacity_scenario": ["1_kWp", "1_kWp"],
    })

def test_normalize_and_interval(raw, config):
    normalized, mapping = normalize_forecast(raw, config)
    assert len(normalized) == 2
    assert infer_interval_hours(normalized.timestamp) == 1.0
    assert mapping["generation"] == "pv_generation_kw"

def test_missing_generation_column_fails(config):
    with pytest.raises(ValueError, match="generation"):
        normalize_forecast(pd.DataFrame({"timestamp": ["2026-01-01Z"], "pv_capacity_kw": [1]}), config)

def test_invalid_timestamp_fails(raw, config):
    raw.loc[0, "timestamp"] = "not-a-date"
    with pytest.raises(ValueError, match="timestamps"):
        normalize_forecast(raw, config)

def test_duplicate_timestamp_capacity_fails(raw, config):
    raw.loc[1, "timestamp"] = raw.loc[0, "timestamp"]
    with pytest.raises(ValueError, match="Duplicate"):
        normalize_forecast(raw, config)

def test_negative_generation_fails(raw, config):
    raw.loc[0, "pv_generation_kw"] = -0.1
    with pytest.raises(ValueError, match="Negative"):
        normalize_forecast(raw, config)

def test_consumption_profiles_reproducible(config):
    ts = pd.to_datetime(["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"])
    a = generate_consumption_profiles(ts, config)
    b = generate_consumption_profiles(ts, config)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 6
    assert set(a.consumption_scenario) == {"LOW", "MEDIUM", "HIGH"}

def test_import_export_and_energy(config):
    forecast = pd.DataFrame({
        "timestamp": pd.to_datetime(["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"]),
        "pv_generation_kw": [4.0, 0.5],
        "pv_capacity_kw": [5.0, 5.0],
        "pv_capacity_scenario": ["5_kWp", "5_kWp"],
        "forecast_retrieved_at": ["test", "test"],
        "generation_method": ["test", "test"],
        "source_weather": ["test", "test"],
        "source_row_index": [0, 1],
    })
    profiles = pd.DataFrame({
        "timestamp": pd.to_datetime(["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"]),
        "consumption_scenario": ["LOW", "LOW"],
        "local_consumption_kw": [1.0, 1.0],
        "consumption_data_type": ["synthetic_assumption"] * 2,
        "consumption_profile_name": ["test"] * 2,
    })
    out = calculate_injection(forecast, profiles)
    assert list(out.injection_status) == ["EXPORT", "IMPORT"]
    assert list(out.net_grid_injection_kw) == [3.0, -0.5]
    assert list(out.net_grid_energy_kwh) == [3.0, -0.5]

def test_summary_gross_export_import(config):
    forecast = pd.DataFrame({
        "timestamp": pd.to_datetime(["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"]),
        "pv_generation_kw": [4.0, 0.5], "pv_capacity_kw": [5.0, 5.0],
        "pv_capacity_scenario": ["5_kWp", "5_kWp"], "forecast_retrieved_at": ["x", "x"],
        "generation_method": ["x", "x"], "source_weather": ["x", "x"], "source_row_index": [0, 1]
    })
    profiles = pd.DataFrame({
        "timestamp": pd.to_datetime(["2026-11-29T10:00:00Z", "2026-11-29T11:00:00Z"]),
        "consumption_scenario": ["LOW", "LOW"], "local_consumption_kw": [1.0, 1.0],
        "consumption_data_type": ["synthetic_assumption"] * 2, "consumption_profile_name": ["x"] * 2
    })
    summary = build_summary(calculate_injection(forecast, profiles)).iloc[0]
    assert summary.gross_estimated_export_energy_kwh == 3.0
    assert summary.gross_estimated_import_energy_kwh == 0.5
    assert summary.net_grid_energy_kwh == 2.5
