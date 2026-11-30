import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
TEST_DB_PATH = Path(tempfile.gettempdir()) / "solar_forecast_phase06_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
try: TEST_DB_PATH.unlink()
except FileNotFoundError: pass
import pytest
from fastapi.testclient import TestClient
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.main import app
from app.models import UrbanCluster, GenerationForecast, InjectionForecast, VariabilityEvent, ManagementRecommendation

@pytest.fixture()
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    cluster = UrbanCluster(code="test_cluster", name="Test Cluster", description="Test fixture", data_scope="test")
    db.add(cluster); db.flush()
    db.add(GenerationForecast(cluster_id=cluster.id, timestamp=datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc), pv_capacity_kw=1.0, capacity_scenario="test", generation_kw=0.4, energy_kwh=0.4, method="test baseline", weather_source="test source"))
    db.add(InjectionForecast(cluster_id=cluster.id, timestamp=datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc), pv_capacity_kw=1.0, capacity_scenario="test", consumption_scenario="LOW", generation_kw=0.4, local_consumption_kw=0.2, net_injection_kw=0.2, net_energy_kwh=0.2, status="EXPORT", consumption_data_type="synthetic_assumption", calculation_method="generation - load"))
    db.add(VariabilityEvent(cluster_id=cluster.id, timestamp=datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc), pv_capacity_kw=1.0, consumption_scenario="LOW", current_injection_kw=0.2, injection_change_kw=0.1, ramp_rate_kw_per_hour=0.1, classification="TEST_EVENT"))
    db.add(ManagementRecommendation(cluster_id=cluster.id, recommendation_code="TEST-1", pv_capacity_kw=1.0, consumption_scenario="LOW", category="Test", triggering_metric="test_metric", observed_value="1", configured_threshold="0", priority="LOW", reason="test reason", suggested_action="test action", evidence_period="test", advisory_only=True))
    db.commit(); db.close()
    with TestClient(app) as test_client: yield test_client
    Base.metadata.drop_all(bind=engine)
