
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PHASE_ROOT = Path(__file__).resolve().parents[3]
CHUNK_SIZE = 100_000
MAX_LIMIT = 1000

REQUIRED_FILES = {
    "phase08_generation": ("feeder_aggregation/data/output/feeder_generation_timeseries.csv",),
    "phase08_consumption": ("feeder_aggregation/data/output/feeder_consumption_timeseries.csv",),
    "phase08_injection": ("feeder_aggregation/data/output/feeder_injection_timeseries.csv",),
    "phase08_variability": ("feeder_aggregation/data/output/feeder_variability_metrics.csv",),
    "phase08_status": ("feeder_aggregation/data/output/feeder_status_summary.csv",),
    "phase09_attenuation": (
    "cloud_transient_simulation/data/output/cloud_attenuation_timeseries.csv",),
    "phase09_injection": ("cloud_transient_simulation/data/output/cloud_adjusted_injection_timeseries.csv",),
    "phase09_events": ("cloud_transient_simulation/data/output/cloud_event_registry.csv",),
    "phase09_impact": ("cloud_transient_simulation/data/output/cloud_event_impact_summary.csv",),
    "phase09_metrics": ("cloud_transient_simulation/data/output/cloud_transient_variability_metrics.csv",),
    "phase10_timeseries": ("voltage_risk_estimation/data/output/voltage_estimation_timeseries.csv",),
    "phase10_events": ("voltage_risk_estimation/data/output/voltage_risk_event_log.csv",),
    "phase10_metrics": ("voltage_risk_estimation/data/output/voltage_risk_metrics.csv",),
    "phase10_sensitivity": ("voltage_risk_estimation/data/output/voltage_sensitivity_results.csv",),
    "phase11_candidates": ("grid_action_simulation/data/output/candidate_action_evaluations.csv",),
    "phase11_selected": ("grid_action_simulation/data/output/selected_grid_actions.csv",),
    "phase11_impact": ("grid_action_simulation/data/output/action_impact_summary.csv",),
    "phase11_battery": ("grid_action_simulation/data/output/battery_soc_timeseries.csv",),
    "phase11_violations": ("grid_action_simulation/data/output/action_constraint_violations.csv",),
    "phase11_conditions": ("grid_action_simulation/data/output/detected_operating_conditions.csv",),
}

def data_root() -> Path:
    raw = os.getenv("SOLARGRID_PHASE_ROOT") or os.getenv("PHASE_DATA_ROOT")
    return Path(raw).expanduser().resolve() if raw else DEFAULT_PHASE_ROOT

def resolve_file(key: str) -> Path:
    rel = REQUIRED_FILES[key][0]
    path = data_root() / rel
    # Support compressed CSVs (for example, candidate_action_evaluations.csv.gz).
    if not path.is_file() and path.suffix == ".csv":
        compressed_path = path.with_suffix(path.suffix + ".gz")
        if compressed_path.is_file():
            path = compressed_path
    if not path.is_file():
        raise HTTPException(status_code=503, detail=f"Required simulation output is unavailable: {rel} (or its .gz version)")
    if not path.is_file():
        raise HTTPException(status_code=503, detail=f"Simulation output path is not a file: {rel}")
    return path

def _validate_filters(feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None, start=None, end=None):
    if pv_capacity_kwp is not None and pv_capacity_kwp <= 0:
        raise HTTPException(status_code=422, detail="pv_capacity_kwp must be greater than zero.")
    if consumption_scenario and consumption_scenario.upper() not in {"LOW", "MEDIUM", "HIGH"}:
        raise HTTPException(status_code=422, detail="consumption_scenario must be LOW, MEDIUM, or HIGH.")
    if start and end and pd.Timestamp(start) > pd.Timestamp(end):
        raise HTTPException(status_code=422, detail="start must be earlier than or equal to end.")

def _apply(df: pd.DataFrame, feeder_id=None, pv_capacity_kwp=None, consumption_scenario=None, start=None, end=None) -> pd.DataFrame:
    for c in ("timestamp",):
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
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
    collected: list[dict[str, Any]] = []
    skipped = 0
    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
        chunk = _apply(chunk, feeder_id, pv_capacity_kwp, consumption_scenario, start, end)
        if chunk.empty:
            continue
        chunk = chunk.replace({pd.NaT: None})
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
        numeric = [
    c
    for c in df.select_dtypes(include="number").columns.tolist()
    if c not in group_by
]

    agg = (
    df.groupby(group_by, dropna=False)[numeric]
    .mean(numeric_only=True)
    .reset_index()
    )
    return _json_safe(agg.to_dict(orient="records"))
    return _json_safe(df.to_dict(orient="records"))

def summary_counts(keys: Iterable[str]) -> dict[str, Any]:
    out = {}
    for key in keys:
        path = resolve_file(key)
        # Count rows without loading the whole file.
        count = 0
        for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE, usecols=[0]):
            count += len(chunk)
        out[key] = count
    return out

def _json_safe(records):
    def clean(v):
        if isinstance(v, (pd.Timestamp,)):
            return v.isoformat()
        if pd.isna(v) if not isinstance(v, (list, dict, tuple)) else False:
            return None
        if hasattr(v, "item"):
            try: return v.item()
            except Exception: pass
        return v
    return [{k: clean(v) for k, v in r.items()} for r in records]

def available_files() -> dict[str, bool]:
    root = data_root()
    result = {}
    for key, rel in REQUIRED_FILES.items():
        path = root / rel[0]
        result[key] = path.is_file() or path.with_suffix(path.suffix + ".gz").is_file()
    return result
