from fastapi import APIRouter
from app.api.routes import health, clusters, forecasts, analysis, dashboard
api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(clusters.router)
api_router.include_router(forecasts.router)
api_router.include_router(analysis.router)
api_router.include_router(dashboard.router)

from app.api.routes import integration
api_router.include_router(integration.router)
