from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import UrbanCluster

def require_cluster(db: Session, cluster_code: str | None):
    if not cluster_code:
        return None
    cluster = db.query(UrbanCluster).filter(UrbanCluster.code == cluster_code).first()
    if cluster is None:
        raise HTTPException(status_code=404, detail=f"Unknown cluster_code: {cluster_code}")
    return cluster
