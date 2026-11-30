from __future__ import annotations
import pandas as pd

def detect_conditions(df: pd.DataFrame, sim: dict, thresholds: dict) -> pd.DataFrame:
    required = {"voltage_pu", "risk_classification", "net_injection_kw", "pv_generation_kw", "timestamp", "feeder_id", "pv_scenario_kwp", "consumption_scenario", "condition"}
    missing = required - set(df.columns)
    if missing: raise ValueError(f"Condition input missing columns: {sorted(missing)}")
    out = df.copy()
    v = pd.to_numeric(out["voltage_pu"], errors="coerce")
    net = pd.to_numeric(out["net_injection_kw"], errors="coerce")
    out["high_voltage_risk"] = v > float(thresholds["normal_max_pu"])
    out["low_voltage_risk"] = v < float(thresholds["normal_min_pu"])
    out["high_solar_export"] = net > float(sim["high_export_threshold_kw"])
    out["high_grid_import"] = net < -abs(float(sim["high_import_threshold_kw"]))
    if "cloud_generation_drop_pct" not in out: out["cloud_generation_drop_pct"] = 0.0
    drop = pd.to_numeric(out["cloud_generation_drop_pct"], errors="coerce").fillna(0.0)
    out["cloud_generation_drop"] = drop >= float(sim["cloud_drop_threshold_pct"])
    flags = []
    priority = []
    for hv, lv, ex, im, cl in zip(out.high_voltage_risk, out.low_voltage_risk, out.high_solar_export, out.high_grid_import, out.cloud_generation_drop):
        f=[]
        if hv: f.append("HIGH_VOLTAGE_RISK")
        if lv: f.append("LOW_VOLTAGE_RISK")
        if ex: f.append("HIGH_SOLAR_EXPORT")
        if im: f.append("HIGH_GRID_IMPORT")
        if cl: f.append("CLOUD_GENERATION_DROP")
        flags.append("|".join(f) if f else "NORMAL_OPERATION")
        priority.append("VOLTAGE_CRITICAL" if (hv or lv) else ("EXPORT" if ex else ("IMPORT" if im else ("CLOUD" if cl else "NORMAL"))))
    out["operating_condition_flags"] = flags
    out["condition_priority"] = priority
    return out
