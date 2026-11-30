
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from fastapi import HTTPException

DEFAULT_PHASE_ROOT = Path(__file__).resolve().parents[3]
CHUNK_SIZE = 100_000
MAX_LIMIT = 1000

REQUIRED_FILES = {
    "phase08_generation": ("feeder_generation_timeseries.csv", "feeder_aggregation/data/output"),
    "phase08_consumption": ("feeder_consumption_timeseries.csv", "feeder_aggregation/data/output"),
    "phase08_injection": ("feeder_injection_timeseries.csv", "feeder_aggregation/data/output"),
    "phase08_variability": ("feeder_variability_metrics.csv", "feeder_aggregation/data/output"),
    "phase08_status": ("feeder_status_summary.csv", "feeder_aggregation/data/output"),
    "phase09_attenuation": ("cloud_attenuation_timeseries.csv", "cloud_transient_simulation/data/output"),
    "phase09_injection": ("cloud_adjusted_injection_timeseries.csv", "cloud_transient_simulation/data/output"),
    "phase09_events": ("cloud_event_registry.csv", "cloud_transient_simulation/data/output"),
    "phase09_impact": ("cloud_event_impact_summary.csv", "cloud_transient_simulation/data/output"),
    "phase09_metrics": ("cloud_transient_variability_metrics.csv", "cloud_transient_simulation/data/output"),
    "phase10_timeseries": ("voltage_estimation_timeseries.csv", "voltage_risk_estimation/data/output"),
    "phase10_events": ("voltage_risk_event_log.csv", "voltage_risk_estimation/data/output"),
    "phase10_metrics": ("voltage_risk_metrics.csv", "voltage_risk_estimation/data/output"),
    "phase10_sensitivity": ("voltage_sensitivity_results.csv", "voltage_risk_estimation/data/output"),
    "phase11_candidates": ("candidate_action_evaluations.csv", "grid_action_simulation/data/output"),
    "phase11_selected": ("selected_grid_actions.csv", "grid_action_simulation/data/output"),
    "phase11_impact": ("action_impact_summary.csv", "grid_action_simulation/data/output"),
    "phase11_battery": ("battery_soc_timeseries.csv", "grid_action_simulation/data/output"),
    "phase11_violations": ("action_constraint_violations.csv", "grid_action_simulation/data/output"),
    "phase11_conditions": ("detected_operating_conditions.csv", "grid_action_simulation/data/output"),
}

LEGACY_PREFIXES = {
    "feeder_aggregation": "phase_08_feeder_aggregation",
    "cloud_transient_simulation": "phase_09_cloud_transient_simulation",
    "voltage_risk_estimation": "phase_10_voltage_risk_estimation",
    "grid_action_simulation": "phase_11_grid_action_simulation",
}


def data_root() -> Path:
    raw = os.getenv("SOLARGRID_PHASE_ROOT") or os.getenv("PHASE_DATA_ROOT")
    return Path(raw).expanduser().resolve() if raw else DEFAULT_PHASE_ROOT


def resolve_file(key: str) -> Path:
    filename, folder = REQUIRED_FILES[key]
    root = data_root()
    folder_name = folder.split("/")[0]
    legacy_folder = LEGACY_PREFIXES.get(folder_name)

    candidates = [root / folder / filename]
    if legacy_folder:
        candidates.append(root / legacy_folder / "data" / "output" / filename)

    for path in candidates:
        if path.is_file():
            return path
        compressed = path.with_suffix(path.suffix + ".gz")
        if compressed.is_file():
            return compressed

    raise HTTPException(
        status_code=503,
        detail=f"Required simulation output is unavailable: {filename} in {folder} or its legacy folder (CSV or CSV.GZ).",
    )


def _validate_filters(feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None, start=None, end=None):
    if pv_capacity_kwp is not None and pv_capacity_kwp <= 0:
        raise HTTPException(status_code=422, detail="pv_capacity_kwp must be greater than zero.")
    if consumption_scenario and consumption_scenario.upper() not in {"LOW", "MEDIUM", "HIGH"}:
        raise HTTPException(status_code=422, detail="consumption_scenario must be LOW, MEDIUM, or HIGH.")
    if start and end and pd.Timestamp(start) > pd.Timestamp(end):
        raise HTTPException(status_code=422, detail="start must be earlier than or equal to end.")


def _apply(df: pd.DataFrame, feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None, start=None, end=None):
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    if feeder_id and "feeder_id" in df.columns:
        df = df[df.feeder_id.astype(str) == str(feeder_id)]
    if pv_capacity_kwp is not None:
        col = "pv_scenario_kwp" if "pv_scenario_kwp" in df.columns else "pv_capacity_kwp"
        if col in df.columns:
            df = df[df[col].astype(float) == float(pv_capacity_kwp)]
    if consumption_scenario and "consumption_scenario" in df.columns:
        df = df[df.consumption_scenario.astype(str).str.upper() == consumption_scenario.upper()]
    if start and "timestamp" in df.columns:
        df = df[df.timestamp >= pd.Timestamp(start)]
    if end and "timestamp" in df.columns:
        df = df[df.timestamp <= pd.Timestamp(end)]
    return df


def filtered_csv(key: str, *, feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None,
                 start=None, end=None, limit=500, offset=0) -> list[dict[str, Any]]:
    _validate_filters(feeder_id, pv_capacity_kwp, consumption_scenario, start, end)
    limit = min(max(int(limit), 1), MAX_LIMIT)
    offset = max(int(offset), 0)
    path = resolve_file(key)
    collected = []
    skipped = 0
    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
        chunk = _apply(chunk, feeder_id, pv_capacity_kwp, consumption_scenario, start, end)
        if chunk.empty:
            continue
        records = chunk.to_dict(orient="records")
        if skipped + len(records) <= offset:
            skipped += len(records)
            continue
        begin = max(0, offset - skipped)
        records = records[begin:]
        take = min(limit - len(collected), len(records))
        collected.extend(records[:take])
        skipped += len(chunk)
        if len(collected) >= limit:
            break
    return _json_safe(collected)


def aggregate_csv(key: str, *, feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None,
                  start=None, end=None, group_by: list[str] | None = None) -> list[dict[str, Any]]:
    _validate_filters(feeder_id, pv_capacity_kwp, consumption_scenario, start, end)
    path = resolve_file(key)
    group_by = group_by or []
    pieces = []
    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
        chunk = _apply(chunk, feeder_id, pv_capacity_kwp, consumption_scenario, start, end)
        if not chunk.empty:
            pieces.append(chunk)
    if not pieces:
        return []
    df = pd.concat(pieces, ignore_index=True)
    if group_by:
        numeric = [c for c in df.select_dtypes(include="number").columns if c not in group_by]
        if not numeric:
            return _json_safe(df[group_by].drop_duplicates().to_dict(orient="records"))
        result = df.groupby(group_by, dropna=False)[numeric].mean(numeric_only=True).reset_index()
        return _json_safe(result.to_dict(orient="records"))
    return _json_safe(df.to_dict(orient="records"))


def summary_counts(keys: Iterable[str]) -> dict[str, Any]:
    out = {}
    for key in keys:
        count = 0
        for chunk in pd.read_csv(resolve_file(key), chunksize=CHUNK_SIZE, usecols=[0]):
            count += len(chunk)
        out[key] = count
    return out


def _json_safe(records):
    def clean(value):
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        if pd.isna(value) if not isinstance(value, (list, dict, tuple)) else False:
            return None
        if hasattr(value, "item"):
            try:
                return value.item()
            except Exception:
                pass
        return value
    return [{key: clean(value) for key, value in record.items()} for record in records]


def available_files() -> dict[str, bool]:
    result = {}
    for key in REQUIRED_FILES:
        try:
            resolve_file(key)
            result[key] = True
        except HTTPException:
            result[key] = False
    return result
