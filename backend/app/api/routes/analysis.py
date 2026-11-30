from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.dependencies import require_cluster
from app.db.session import get_db
from app.models import VariabilityEvent, ManagementRecommendation, VariabilityMetric
from app.schemas.common import EventOut, RecommendationOut, VariabilityMetricOut
router = APIRouter(tags=["analysis"])
@router.get("/variability/events", response_model=list[EventOut])
def variability_events(cluster_code: str | None = None, priority_class: str | None = None, limit: int = Query(default=500, ge=1, le=5000), db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    q = db.query(VariabilityEvent)
    if cluster: q = q.filter(VariabilityEvent.cluster_id == cluster.id)
    if priority_class: q = q.filter(VariabilityEvent.classification == priority_class)
    return q.order_by(VariabilityEvent.timestamp).limit(limit).all()
@router.get("/recommendations", response_model=list[RecommendationOut])
def recommendations(cluster_code: str | None = None, priority: str | None = None, consumption_scenario: str | None = None, limit: int = Query(default=500, ge=1, le=5000), db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    q = db.query(ManagementRecommendation)
    if cluster: q = q.filter(ManagementRecommendation.cluster_id == cluster.id)
    if priority: q = q.filter(ManagementRecommendation.priority == priority.upper())
    if consumption_scenario: q = q.filter(ManagementRecommendation.consumption_scenario == consumption_scenario.upper())
    return q.order_by(ManagementRecommendation.priority, ManagementRecommendation.id).limit(limit).all()

@router.get("/variability/metrics", response_model=list[VariabilityMetricOut])
def variability_metrics(cluster_code: str | None = None, capacity_kw: float | None = None, consumption_scenario: str | None = None, limit: int = Query(default=500, ge=1, le=5000), db: Session = Depends(get_db)):
    cluster = require_cluster(db, cluster_code)
    q = db.query(VariabilityMetric)
    if cluster: q = q.filter(VariabilityMetric.cluster_id == cluster.id)
    if capacity_kw is not None: q = q.filter(VariabilityMetric.pv_capacity_kw == capacity_kw)
    if consumption_scenario: q = q.filter(VariabilityMetric.consumption_scenario == consumption_scenario.upper())
    return q.order_by(VariabilityMetric.pv_capacity_kw, VariabilityMetric.consumption_scenario).limit(limit).all()
