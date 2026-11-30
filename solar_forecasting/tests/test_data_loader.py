from pathlib import Path
import pandas as pd
import pytest
from src.data_loader import load_forecast, DataValidationError

def test_forecast_loader_filters_future_flag_and_returns_retrieval_time(tmp_path):
    p = tmp_path / "forecast.csv"
    pd.DataFrame({
        "timestamp_utc": ["2026-11-29T00:00:00Z", "2026-11-29T01:00:00Z"],
        "ghi_w_m2": [0, 200], "temperature_c": [25, 26],
        "is_future_at_retrieval": [False, True],
        "forecast_retrieved_at_utc": ["2026-11-28T23:00:00Z"] * 2
    }).to_csv(p, index=False)
    from src.data_loader import load_forecast
    df, retrieved = load_forecast(p)
    assert len(df) == 1
    assert df.iloc[0].ghi_w_m2 == 200
    assert retrieved == pd.Timestamp("2026-11-28T23:00:00Z")

def test_historical_loader_finds_source_specific_columns():
    from src.data_loader import load_historical
    df = load_historical()
    assert len(df) == 8784
    assert "ghi_w_m2" in df and "temperature_c" in df
