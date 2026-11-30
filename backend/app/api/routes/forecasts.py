from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.dependencies import require_cluster
from app.db.session import get_db
from app.models import GenerationForecast, InjectionForecast
from app.schemas.common import GenerationOut, InjectionOut
router = APIRouter(tags=["forecasts"])
def apply_filters(query, model, cluster, start, end, capacity, scenario):
    if cluster: query = query.filter(model.cluster_id == cluster.id)
    if start: query = query.filter(model.timestamp >= start)
    if end: query = query.filter(model.timestamp <= end)
    if capacity is not None: query = query.filter(model.pv_capacity_kw == capacity)
    if scenario: query = query.filter(model.consumption_scenario == scenario) if model is InjectionForecast else query.filter(model.capacity_scenario == scenario)
    return query
@router.get("/forecasts/generation", response_model=list[GenerationOut])
def generation_forecasts(cluster_code: str | None = None, start: datetime | None = None, end: datetime | None = None, capacity_kw: float | None = Query(default=None, gt=0), limit: int = Query(default=500, ge=1, le=5000), db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    q = db.query(GenerationForecast)
    if cluster: q = q.filter(GenerationForecast.cluster_id == cluster.id)
    if start: q = q.filter(GenerationForecast.timestamp >= start)
    if end: q = q.filter(GenerationForecast.timestamp <= end)
    if capacity_kw is not None: q = q.filter(GenerationForecast.pv_capacity_kw == capacity_kw)
    return q.order_by(GenerationForecast.timestamp).limit(limit).all()
@router.get("/forecasts/injection", response_model=list[InjectionOut])
def injection_forecasts(cluster_code: str | None = None, start: datetime | None = None, end: datetime | None = None, capacity_kw: float | None = Query(default=None, gt=0), consumption_scenario: str | None = None, limit: int = Query(default=500, ge=1, le=5000), db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    q = db.query(InjectionForecast)
    if cluster: q = q.filter(InjectionForecast.cluster_id == cluster.id)
    if start: q = q.filter(InjectionForecast.timestamp >= start)
    if end: q = q.filter(InjectionForecast.timestamp <= end)
    if capacity_kw is not None: q = q.filter(InjectionForecast.pv_capacity_kw == capacity_kw)
    if consumption_scenario: q = q.filter(InjectionForecast.consumption_scenario == consumption_scenario.upper())
    return q.order_by(InjectionForecast.timestamp).limit(limit).all()
