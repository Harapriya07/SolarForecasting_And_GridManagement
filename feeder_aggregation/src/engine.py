from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

LOG = logging.getLogger(__name__)
TOL = 1e-9


def build_registry(cfg: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for feeder in cfg["feeders"]:
        caps = list(map(float, feeder["capacity_distribution_kwp"]))
        rooftop_count = int(feeder["rooftops"])
        if not caps:
            caps = [1.0]
        for i in range(rooftop_count):
            cap = caps[i % len(caps)]
            rows.append({
                "installation_id": f"{feeder['feeder_id']}-RT-{i+1:03d}",
                "feeder_id": feeder["feeder_id"],
                "pv_capacity_kwp": cap,
                "rooftop_count": 1,
                "adoption_factor": float(feeder["adoption_factor"]),
                "households_assigned": max(1, int(round(feeder["households"] / max(rooftop_count, 1)))),
                "consumption_assumption": "Feeder household count × configured scenario profile; synthetic only"
            })
    return pd.DataFrame(rows)


def select_reference_generation(gen: pd.DataFrame, reference_capacity_kwp: float) -> pd.DataFrame:
    df = gen.copy()
    if df.empty:
        raise ValueError("Generation input is empty")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["generation"] = pd.to_numeric(df["generation"], errors="coerce")
    df = df.dropna(subset=["timestamp", "generation"])
    if "reference_capacity_kwp" in df:
        cap = pd.to_numeric(df["reference_capacity_kwp"], errors="coerce")
        mask = np.isclose(cap, reference_capacity_kwp, rtol=1e-6, atol=1e-9)
        if mask.any():
            df = df.loc[mask].copy()
    df = df.sort_values("timestamp")
    # If the input contains duplicate scenario records, use only one matching reference series.
    if df["timestamp"].duplicated().any():
        df = df.groupby("timestamp", as_index=False)["generation"].mean()
    df["generation_per_kwp"] = df["generation"] / float(reference_capacity_kwp)
    if (df["generation_per_kwp"] < -TOL).any():
        raise ValueError("Negative generation detected in Phase 03 input")
    return df[["timestamp", "generation_per_kwp"]]


def aggregate_generation(reference: pd.DataFrame, registry: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    ref = reference.copy()
    frames = []
    for _, inst in registry.iterrows():
        # Adoption is applied exactly once: it scales the participating installation capacity.
        for scenario_kwp in cfg["engine"]["selected_pv_capacity_scenarios_kwp"]:
            series = ref[["timestamp", "generation_per_kwp"]].copy()
            series["installation_id"] = inst["installation_id"]
            series["feeder_id"] = inst["feeder_id"]
            series["pv_scenario_kwp"] = float(scenario_kwp)
            # The reference generation is normalized per kWp, so each scenario remains an
            # alternative scenario rather than being added to the other capacity scenarios.
            series["generation_kwh"] = series["generation_per_kwp"] * float(inst["pv_capacity_kwp"]) * float(inst["adoption_factor"]) * (float(scenario_kwp) / float(cfg["engine"]["reference_pv_capacity_kwp"]))
            frames.append(series[["timestamp", "installation_id", "feeder_id", "pv_scenario_kwp", "generation_kwh"]])
    installation = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not installation.empty and (installation["generation_kwh"] < -TOL).any():
        raise ValueError("Aggregated installation generation is negative")
    agg = installation.groupby(["timestamp", "feeder_id", "pv_scenario_kwp"], as_index=False)["generation_kwh"].sum()
    agg = agg.rename(columns={"generation_kwh": "generation_kwh"})
    return agg


def hourly_profile(cfg: dict[str, Any]) -> np.ndarray:
    return np.asarray(cfg["consumption"]["hourly_profile"], dtype=float)


def aggregate_consumption(timestamps: pd.Series, cfg: dict[str, Any]) -> pd.DataFrame:
    ts = pd.Series(pd.to_datetime(timestamps)).drop_duplicates().sort_values().reset_index(drop=True)
    profile = hourly_profile(cfg)
    rows = []
    multipliers = cfg["consumption"]["scenario_multipliers"]
    for feeder in cfg["feeders"]:
        for scenario, multiplier in multipliers.items():
            base_daily = float(cfg["consumption"]["base_household_daily_kwh"]) * float(feeder["households"])
            for t in ts:
                kwh = base_daily * float(multiplier) * profile[t.hour]
                rows.append({"timestamp": t, "feeder_id": feeder["feeder_id"], "consumption_scenario": scenario, "consumption_kwh": kwh})
    return pd.DataFrame(rows)


def classify_status(net: pd.Series, tolerance: float) -> pd.Series:
    return pd.Series(np.where(net > tolerance, "EXPORT", np.where(net < -tolerance, "IMPORT", "BALANCED")), index=net.index)


def calculate_injection(generation: pd.DataFrame, consumption: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    gen = generation.rename(columns={"pv_scenario_kwp": "pv_capacity_scenario_kwp"}).copy()
    gen["pv_capacity_scenario_kwp"] = gen["pv_capacity_scenario_kwp"].astype(float)
    cons = consumption.copy()
    scenarios = cfg["engine"]["selected_consumption_scenarios"]
    gen = gen[gen["pv_capacity_scenario_kwp"].isin(cfg["engine"]["selected_pv_capacity_scenarios_kwp"])]
    gen = gen.assign(_key=1).merge(pd.DataFrame({"consumption_scenario": scenarios, "_key": 1}), on="_key").drop(columns="_key")
    out = gen.merge(cons, on=["timestamp", "feeder_id", "consumption_scenario"], how="left", validate="many_to_one")
    out["consumption_kwh"] = out["consumption_kwh"].fillna(0.0)
    out["net_injection_kwh"] = out["generation_kwh"] - out["consumption_kwh"]
    out["status"] = classify_status(out["net_injection_kwh"], float(cfg["engine"]["balance_tolerance_kwh"]))
    return out.sort_values(["pv_capacity_scenario_kwp", "consumption_scenario", "feeder_id", "timestamp"]).reset_index(drop=True)


def add_ramp_rate(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    keys = ["feeder_id", "pv_capacity_scenario_kwp", "consumption_scenario"]
    out = out.sort_values(keys + ["timestamp"]).reset_index(drop=True)
    out["elapsed_hours"] = out.groupby(keys)["timestamp"].diff().dt.total_seconds() / 3600.0
    delta = out.groupby(keys)["net_injection_kwh"].diff()
    valid = out["elapsed_hours"].notna() & (out["elapsed_hours"] > 0)
    out["ramp_rate_kwh_per_hour"] = np.where(valid, delta / out["elapsed_hours"], np.nan)
    out["absolute_ramp_rate_kwh_per_hour"] = out["ramp_rate_kwh_per_hour"].abs()
    return out


def variability_metrics(injection: pd.DataFrame) -> pd.DataFrame:
    df = add_ramp_rate(injection)
    keys = ["feeder_id", "pv_capacity_scenario_kwp", "consumption_scenario"]
    rows = []
    for key, g in df.groupby(keys, sort=True):
        elapsed = g["elapsed_hours"].dropna()
        transitions = ((g["status"] != g["status"].shift(1)) & g["status"].shift(1).notna()).sum()
        rows.append({
            "feeder_id": key[0], "pv_capacity_scenario_kwp": key[1], "consumption_scenario": key[2],
            "hourly_observations": int(len(g)),
            "total_estimated_generation_kwh": float(g["generation_kwh"].sum()),
            "mean_generation_kwh": float(g["generation_kwh"].mean()),
            "maximum_generation_kwh": float(g["generation_kwh"].max()),
            "minimum_generation_kwh": float(g["generation_kwh"].min()),
            "mean_local_consumption_kwh": float(g["consumption_kwh"].mean()),
            "mean_net_injection_kwh": float(g["net_injection_kwh"].mean()),
            "maximum_net_injection_kwh": float(g["net_injection_kwh"].max()),
            "minimum_net_injection_kwh": float(g["net_injection_kwh"].min()),
            "std_net_injection_kwh": float(g["net_injection_kwh"].std(ddof=0)),
            "maximum_absolute_ramp_rate_kwh_per_hour": float(g["absolute_ramp_rate_kwh_per_hour"].max(skipna=True)) if g["absolute_ramp_rate_kwh_per_hour"].notna().any() else 0.0,
            "average_absolute_ramp_rate_kwh_per_hour": float(g["absolute_ramp_rate_kwh_per_hour"].mean(skipna=True)) if g["absolute_ramp_rate_kwh_per_hour"].notna().any() else 0.0,
            "export_interval_pct": float((g["status"] == "EXPORT").mean() * 100),
            "import_interval_pct": float((g["status"] == "IMPORT").mean() * 100),
            "balanced_interval_pct": float((g["status"] == "BALANCED").mean() * 100),
            "export_import_transitions": int(transitions),
            "elapsed_hours_observed": float(elapsed.sum()) if not elapsed.empty else 0.0,
        })
    return pd.DataFrame(rows)


def status_summary(injection: pd.DataFrame) -> pd.DataFrame:
    keys = ["feeder_id", "pv_capacity_scenario_kwp", "consumption_scenario"]
    counts = injection.groupby(keys + ["status"], as_index=False).size().rename(columns={"size": "interval_count"})
    totals = injection.groupby(keys, as_index=False).size().rename(columns={"size": "total_intervals"})
    out = counts.merge(totals, on=keys, how="left")
    out["interval_pct"] = out["interval_count"] / out["total_intervals"] * 100
    return out.sort_values(keys + ["status"])


def validate_outputs(registry: pd.DataFrame, generation: pd.DataFrame, injection: pd.DataFrame, cfg: dict[str, Any]) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    checks["negative_configured_capacity"] = bool((registry["pv_capacity_kwp"] <= 0).any())
    checks["negative_generation"] = bool((generation["generation_kwh"] < -TOL).any())
    checks["duplicate_feeder_timestamp_scenario"] = bool(injection.duplicated(["feeder_id", "timestamp", "pv_capacity_scenario_kwp", "consumption_scenario"]).any())
    checks["invalid_status"] = bool((~injection["status"].isin(["EXPORT", "IMPORT", "BALANCED"])).any())
    checks["missing_timestamps"] = bool(injection["timestamp"].isna().any())
    max_capacity = registry.groupby("feeder_id").apply(lambda g: (g["pv_capacity_kwp"] * g["adoption_factor"]).sum(), include_groups=False)
    upper = injection.merge(max_capacity.rename("base_effective_capacity_kwp"), on="feeder_id", how="left")
    upper["scenario_effective_capacity_kwp"] = upper["base_effective_capacity_kwp"] * (upper["pv_capacity_scenario_kwp"] / float(cfg["engine"]["reference_pv_capacity_kwp"]))
    # The configured model is hourly and generation per kWp is constrained to <=1 in the fallback.
    checks["generation_exceeds_configured_hourly_capacity"] = bool((upper["generation_kwh"] > upper["scenario_effective_capacity_kwp"] + 1e-6).any())
    checks["status_math_consistent"] = bool(((injection["net_injection_kwh"] > cfg["engine"]["balance_tolerance_kwh"]) & (injection["status"] != "EXPORT")).any() or ((injection["net_injection_kwh"] < -cfg["engine"]["balance_tolerance_kwh"]) & (injection["status"] != "IMPORT")).any() or ((injection["net_injection_kwh"].abs() <= cfg["engine"]["balance_tolerance_kwh"]) & (injection["status"] != "BALANCED")).any())
    checks["passed"] = not any(checks.values())
    return checks


def save_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    if "timestamp" in out:
        out["timestamp"] = pd.to_datetime(out["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    out.to_csv(path, index=False)
