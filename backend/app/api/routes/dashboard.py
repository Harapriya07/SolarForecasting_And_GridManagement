from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api.dependencies import require_cluster
from app.db.session import get_db
from app.models import GenerationForecast, InjectionForecast, VariabilityEvent, ManagementRecommendation
router = APIRouter(prefix="/dashboard", tags=["dashboard"])
@router.get("/summary")
def dashboard_summary(cluster_code: str | None = None, db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    filters = lambda model: [model.cluster_id == cluster.id] if cluster else []
    gen_count = db.query(func.count(GenerationForecast.id)).filter(*filters(GenerationForecast)).scalar() or 0
    inj_count = db.query(func.count(InjectionForecast.id)).filter(*filters(InjectionForecast)).scalar() or 0
    event_count = db.query(func.count(VariabilityEvent.id)).filter(*filters(VariabilityEvent)).scalar() or 0
    rec_count = db.query(func.count(ManagementRecommendation.id)).filter(*filters(ManagementRecommendation)).scalar() or 0
    status_rows = db.query(InjectionForecast.status, func.count(InjectionForecast.id)).filter(*filters(InjectionForecast)).group_by(InjectionForecast.status).all()
    priorities = db.query(ManagementRecommendation.priority, func.count(ManagementRecommendation.id)).filter(*filters(ManagementRecommendation)).group_by(ManagementRecommendation.priority).all()
    return {"cluster_code": cluster.code if cluster else None, "record_counts": {"generation_forecasts": gen_count, "injection_forecasts": inj_count, "variability_events": event_count, "recommendations": rec_count}, "injection_status_counts": {k: v for k, v in status_rows}, "recommendation_priority_counts": {k: v for k, v in priorities}, "data_notice": "Forecasts and grid-injection values are estimates based on the project pipeline. Consumption scenarios are synthetic assumptions, not measured household or feeder telemetry."}
