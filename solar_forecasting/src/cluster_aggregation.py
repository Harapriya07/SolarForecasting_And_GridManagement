"""Scenario aggregation helper; requires externally verified capacities per cluster."""
import pandas as pd

def aggregate_verified_clusters(forecasts: pd.DataFrame, capacity_registry: pd.DataFrame) -> pd.DataFrame:
    required = {"cluster_id", "capacity_kwp"}
    if not required.issubset(capacity_registry.columns):
        raise ValueError(f"Capacity registry must contain {sorted(required)}")
    if capacity_registry["cluster_id"].duplicated().any() or (capacity_registry["capacity_kwp"] <= 0).any():
        raise ValueError("Cluster IDs must be unique and capacities positive")
    if "cluster_id" not in forecasts:
        raise ValueError("Forecast input must have cluster_id; do not replicate one query point across clusters")
    merged = forecasts.merge(capacity_registry, on="cluster_id", validate="many_to_one")
    return merged.groupby("timestamp_utc", as_index=False).agg(total_generation_kw=("forecast_generation_kw", "sum"), cluster_count=("cluster_id", "nunique"))
