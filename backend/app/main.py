from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.router import api_router
app = FastAPI(title=settings.app_name, version="0.1.0", description="Decision-support API for rooftop solar generation forecasts, estimated grid injection, variability events and advisory recommendations. Estimates are not live grid telemetry.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"], allow_headers=["*"])
app.include_router(api_router, prefix=settings.api_v1_prefix)
@app.get("/", tags=["root"])
def root():
    return {"message": settings.app_name, "docs": "/docs", "api_prefix": settings.api_v1_prefix}
