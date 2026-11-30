"""Load the validated Phase 04/05 CSV outputs into the configured database."""
from pathlib import Path
import pandas as pd
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import UrbanCluster, DataSource, GenerationForecast, InjectionForecast, VariabilityEvent, ManagementRecommendation, VariabilityMetric

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "input"

def as_dt(value):
    if pd.isna(value) or value == "": return None
    return pd.to_datetime(value, utc=True).to_pydatetime()

def seed():
    required = ["grid_injection_estimates.csv", "injection_summary.csv", "variability_metrics.csv", "fluctuation_events.csv", "grid_management_recommendations.csv"]
    missing = [name for name in required if not (DATA / name).exists()]
    if missing: raise FileNotFoundError(f"Missing seed CSVs: {missing}")
    db = SessionLocal()
    try:
        cluster = db.scalar(select(UrbanCluster).where(UrbanCluster.code == "bhubaneswar_reference"))
        if cluster is None:
            cluster = UrbanCluster(code="bhubaneswar_reference", name="Bhubaneswar Representative Weather Point", description="Representative city-level weather reference used by the current prototype; not five independently measured urban-cluster datasets.", data_scope="representative_weather_point")
            db.add(cluster); db.flush()
        sources = [
            ("open_meteo_forecast", "Open-Meteo forecast API", "forecast_estimate", "Weather forecast inputs used by the Phase 03 physics-informed PV estimate."),
            ("synthetic_load_profiles", "Illustrative consumption profiles", "synthetic_assumption", "Editable LOW/MEDIUM/HIGH local-consumption assumptions; not measured household load."),
            ("phase05_analysis", "Phase 05 variability analysis outputs", "scenario_analysis", "Derived metrics, event flags and advisory recommendations."),
        ]
        for code, name, classification, description in sources:
            if db.scalar(select(DataSource).where(DataSource.code == code)) is None:
                db.add(DataSource(code=code, name=name, classification=classification, description=description))
        db.flush()
        def already(model): return db.query(model).filter(model.cluster_id == cluster.id).count() > 0
        if not already(InjectionForecast):
            df = pd.read_csv(DATA / "grid_injection_estimates.csv")
            for r in df.to_dict("records"):
                db.add(InjectionForecast(cluster_id=cluster.id, timestamp=as_dt(r["timestamp"]), pv_capacity_kw=float(r["pv_capacity_kw"]), capacity_scenario=str(r["pv_capacity_scenario"]), consumption_scenario=str(r["consumption_scenario"]), generation_kw=float(r["pv_generation_kw"]), local_consumption_kw=float(r["local_consumption_kw"]), net_injection_kw=float(r["net_grid_injection_kw"]), net_energy_kwh=float(r["net_grid_energy_kwh"]), status=str(r["injection_status"]), consumption_data_type=str(r["consumption_data_type"]), calculation_method=str(r["calculation_method"]), data_classification="scenario_estimate"))
        if not already(GenerationForecast):
            df = pd.read_csv(DATA / "grid_injection_estimates.csv").drop_duplicates(subset=["timestamp", "pv_capacity_kw"])
            for r in df.to_dict("records"):
                db.add(GenerationForecast(cluster_id=cluster.id, timestamp=as_dt(r["timestamp"]), pv_capacity_kw=float(r["pv_capacity_kw"]), capacity_scenario=str(r["pv_capacity_scenario"]), generation_kw=float(r["pv_generation_kw"]), energy_kwh=float(r["pv_energy_kwh"]), method=str(r["generation_method"]), weather_source=str(r["source_weather"]), retrieved_at=as_dt(r["forecast_retrieved_at"]), data_classification="forecast_estimate"))
        if not already(VariabilityEvent):
            df = pd.read_csv(DATA / "fluctuation_events.csv")
            for r in df.to_dict("records"):
                db.add(VariabilityEvent(cluster_id=cluster.id, timestamp=as_dt(r["timestamp_utc"]), pv_capacity_kw=float(r["pv_capacity_kw"]), consumption_scenario=str(r["consumption_scenario"]), previous_injection_kw=None if pd.isna(r["previous_injection_kw"]) else float(r["previous_injection_kw"]), current_injection_kw=float(r["current_injection_kw"]), injection_change_kw=float(r["injection_change_kw"]), ramp_rate_kw_per_hour=float(r["ramp_rate_kw_per_hour"]), classification=str(r["event_classification"]), previous_status=None if pd.isna(r["previous_status"]) else str(r["previous_status"]), current_status=None if pd.isna(r["current_status"]) else str(r["current_status"])))
        if not already(ManagementRecommendation):
            df = pd.read_csv(DATA / "grid_management_recommendations.csv")
            for r in df.to_dict("records"):
                db.add(ManagementRecommendation(recommendation_code=str(r["recommendation_id"]), cluster_id=cluster.id, pv_capacity_kw=None if pd.isna(r["pv_capacity_kw"]) else float(r["pv_capacity_kw"]), consumption_scenario=str(r["consumption_scenario"]), category=str(r["category"]), triggering_metric=str(r["triggering_metric"]), observed_value=str(r["observed_value"]), configured_threshold=str(r["configured_threshold"]), priority=str(r["priority"]), reason=str(r["reason"]), suggested_action=str(r["suggested_action"]), evidence_period=str(r["evidence_period"]), advisory_only=bool(r["advisory_only"])))
        if not already(VariabilityMetric):
            df = pd.read_csv(DATA / "variability_metrics.csv")
            for r in df.to_dict("records"):
                db.add(VariabilityMetric(cluster_id=cluster.id, pv_capacity_kw=float(r["pv_capacity_kw"]), capacity_scenario=str(r["pv_capacity_scenario"]), consumption_scenario=str(r["consumption_scenario"]), observations=int(r["observations"]), mean_net_injection_kw=float(r["mean_net_injection_kw"]), max_net_injection_kw=float(r["max_net_injection_kw"]), min_net_injection_kw=float(r["min_net_injection_kw"]), std_net_injection_kw=float(r["std_net_injection_kw"]), max_absolute_ramp_rate_kw_per_hour=float(r["max_absolute_ramp_rate_kw_per_hour"]), export_interval_pct=float(r["export_interval_pct"]), import_interval_pct=float(r["import_interval_pct"])))
        db.commit()
        print({"cluster": cluster.code, "generation_forecasts": db.query(GenerationForecast).count(), "injection_forecasts": db.query(InjectionForecast).count(), "variability_events": db.query(VariabilityEvent).count(), "recommendations": db.query(ManagementRecommendation).count(), "variability_metrics": db.query(VariabilityMetric).count()})
    except Exception:
        db.rollback(); raise
    finally: db.close()

if __name__ == "__main__": seed()
