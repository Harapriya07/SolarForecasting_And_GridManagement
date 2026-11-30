import pandas as pd

ALIASES = {
    "timestamp": [
        "timestamp", "timestamp_utc", "datetime", "time"
    ],
    "generation": [
        "pv_generation_kw", "forecast_generation_kw",
        "generation_kw", "predicted_generation_kw"
    ],
    "capacity": [
        "pv_capacity_kw", "capacity_scenario_kwp",
        "capacity_kwp", "installed_capacity_kw"
    ],
    "capacity_scenario": [
        "pv_capacity_scenario", "capacity_scenario_type",
        "capacity_scenario"
    ],
    "retrieved_at": [
        "retrieved_at", "forecast_retrieved_at_utc",
        "forecast_retrieved_at", "retrieval_timestamp"
    ],
    "generation_method": [
        "generation_method", "model_method", "method"
    ],
    "weather_source": [
        "weather_source", "source", "data_source"
    ]
}
def _resolve(columns, candidates, field):
    normalized = {str(c).strip().lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in normalized:
            return normalized[candidate.lower()]
    raise ValueError(f"Could not identify {field} column. Available columns: {list(columns)}")

def normalize_forecast(df, config):
    if df.empty:
        raise ValueError("Phase 03 forecast CSV is empty.")
    candidates = config["classification"]
    mapping = {}

    for field in ["timestamp", "generation", "capacity"]:
        configured = candidates.get(f"{field}_column_candidates", [])
        field_candidates = list(configured) + [
            c for c in ALIASES[field] if c not in configured
        ]
        mapping[field] = _resolve(df.columns, field_candidates, field)

    for field in ["capacity_scenario", "retrieved_at", "generation_method", "weather_source"]:
        configured = candidates.get(f"{field}_column_candidates", [])
        field_candidates = list(configured) + [
            c for c in ALIASES[field] if c not in configured
        ]
        try:
            mapping[field] = _resolve(df.columns, field_candidates, field)
        except ValueError:
            mapping[field] = None

    out = pd.DataFrame()
    out["timestamp"] = pd.to_datetime(df[mapping["timestamp"]], errors="coerce", utc=True)
    out["pv_generation_kw"] = pd.to_numeric(df[mapping["generation"]], errors="coerce")
    out["pv_capacity_kw"] = pd.to_numeric(df[mapping["capacity"]], errors="coerce")
    out["pv_capacity_scenario"] = (
        df[mapping["capacity_scenario"]].astype(str)
        if mapping["capacity_scenario"] else out["pv_capacity_kw"].map(lambda x: f"{x:g}_kWp" if pd.notna(x) else None)
    )
    out["forecast_retrieved_at"] = (
        df[mapping["retrieved_at"]].astype(str) if mapping["retrieved_at"] else "not_provided"
    )
    out["generation_method"] = (
        df[mapping["generation_method"]].astype(str) if mapping["generation_method"] else "not_provided"
    )
    out["source_weather"] = (
        df[mapping["weather_source"]].astype(str) if mapping["weather_source"] else "not_provided"
    )
    out["source_row_index"] = range(len(out))

    if out["timestamp"].isna().any():
        raise ValueError("Invalid or missing forecast timestamps found.")
    if out["pv_generation_kw"].isna().any():
        raise ValueError("Invalid or missing PV generation values found.")
    if out["pv_capacity_kw"].isna().any() or (out["pv_capacity_kw"] <= 0).any():
        raise ValueError("PV capacity must contain positive numeric kW values.")
    if (out["pv_generation_kw"] < 0).any():
        raise ValueError("Negative PV generation values are invalid.")
    if out.duplicated(["timestamp", "pv_capacity_kw"]).any():
        raise ValueError("Duplicate timestamp + PV capacity combinations found.")
    return out.sort_values(["timestamp", "pv_capacity_kw"]).reset_index(drop=True), mapping

def infer_interval_hours(timestamps):
    unique = pd.Series(pd.to_datetime(timestamps, utc=True).drop_duplicates().sort_values())
    if len(unique) < 2:
        raise ValueError("At least two unique timestamps are required to infer forecast interval.")
    deltas = unique.diff().dropna().dt.total_seconds() / 3600
    if (deltas <= 0).any():
        raise ValueError("Forecast timestamps must be strictly increasing.")
    if deltas.nunique() != 1:
        raise ValueError(
            "Forecast intervals are irregular. This phase requires regular intervals; "
            "do not silently apply a single interval duration."
        )
    return float(deltas.iloc[0])
