import pandas as pd

def calculate_injection(forecast, profiles, tolerance_kw=1e-6):
    merged = forecast.merge(profiles, on="timestamp", how="inner", validate="many_to_many")
    if merged.empty:
        raise ValueError("No timestamps overlap between solar forecast and consumption profiles.")
    merged["net_grid_injection_kw"] = (
        merged["pv_generation_kw"] - merged["local_consumption_kw"]
    )
    merged["interval_hours"] = merged["timestamp"].map({})
    # Infer duration from the unique timestamp sequence, not row ordering across scenarios.
    unique_ts = pd.Series(merged["timestamp"].drop_duplicates().sort_values())
    deltas = unique_ts.diff().dropna().dt.total_seconds() / 3600
    if len(deltas) == 0 or (deltas <= 0).any() or deltas.nunique() != 1:
        raise ValueError("Cannot calculate energy: timestamps must have a regular interval.")
    interval = float(deltas.iloc[0])
    merged["interval_hours"] = interval
    merged["pv_energy_kwh"] = merged["pv_generation_kw"] * interval
    merged["local_consumption_energy_kwh"] = merged["local_consumption_kw"] * interval
    merged["net_grid_energy_kwh"] = merged["net_grid_injection_kw"] * interval
    merged["injection_status"] = "BALANCED"
    merged.loc[merged["net_grid_injection_kw"] > tolerance_kw, "injection_status"] = "EXPORT"
    merged.loc[merged["net_grid_injection_kw"] < -tolerance_kw, "injection_status"] = "IMPORT"
    merged["calculation_method"] = "pv_generation_minus_synthetic_local_consumption"
    return merged.sort_values(
        ["timestamp", "pv_capacity_kw", "consumption_scenario"]
    ).reset_index(drop=True)
