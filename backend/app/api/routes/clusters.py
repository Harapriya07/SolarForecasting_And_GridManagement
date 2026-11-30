from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import UrbanCluster
from app.schemas.common import ClusterOut
router = APIRouter(prefix="/clusters", tags=["clusters"])
@router.get("", response_model=list[ClusterOut])
def list_clusters(db: Session = Depends(get_db)):
    return db.query(UrbanCluster).order_by(UrbanCluster.name).all()
