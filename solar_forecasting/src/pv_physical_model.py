from __future__ import annotations
import numpy as np
import pandas as pd

def estimate_pv_power(ghi_w_m2, ambient_temp_c, capacity_kwp: float, *, performance_ratio=0.80, noct_c=45.0, temperature_coefficient_per_c=-0.004, reference_cell_temperature_c=25.0, irradiance_reference_w_m2=1000.0):
    """Estimate AC-equivalent power from horizontal irradiance using a transparent simplified PV model.

    GHI is used as a proxy for plane-of-array irradiance because no verified tilted-plane data
    or rooftop orientation/tilt is available. Results are scenario estimates, not measurements.
    """
    if capacity_kwp <= 0:
        raise ValueError("capacity_kwp must be positive")
    ghi = np.maximum(np.asarray(ghi_w_m2, dtype=float), 0.0)
    temp = np.asarray(ambient_temp_c, dtype=float)
    cell_temp = temp + ((noct_c - 20.0) / 800.0) * ghi
    temp_factor = np.maximum(0.0, 1.0 + temperature_coefficient_per_c * (cell_temp - reference_cell_temperature_c))
    dc_equiv = capacity_kwp * (ghi / irradiance_reference_w_m2) * temp_factor
    ac_estimate = dc_equiv * performance_ratio
    return np.clip(ac_estimate, 0.0, capacity_kwp)

def add_scenario_forecasts(weather: pd.DataFrame, config: dict, *, method: str) -> pd.DataFrame:
    p = config["pv_model"]
    records = []
    for capacity in p["scenarios_kwp"]:
        power = estimate_pv_power(weather["ghi_w_m2"], weather["temperature_c"], float(capacity),
            performance_ratio=p["performance_ratio"], noct_c=p["noct_c"],
            temperature_coefficient_per_c=p["temperature_coefficient_per_c"],
            reference_cell_temperature_c=p["reference_cell_temperature_c"],
            irradiance_reference_w_m2=p["irradiance_reference_w_m2"])
        frame = weather.copy()
        frame["capacity_scenario_kwp"] = float(capacity)
        frame["capacity_scenario_type"] = p["scenario_label"]
        frame["forecast_generation_kw"] = power
        frame["forecast_energy_kwh"] = power * float(p["interval_hours"])
        frame["model_method"] = method
        frame["performance_ratio_assumption"] = p["performance_ratio"]
        frame["noct_assumption_c"] = p["noct_c"]
        frame["temperature_coefficient_per_c"] = p["temperature_coefficient_per_c"]
        frame["irradiance_proxy"] = "GHI horizontal; not plane-of-array"
        records.append(frame)
    return pd.concat(records, ignore_index=True)
