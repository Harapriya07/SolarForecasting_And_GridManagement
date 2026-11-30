from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class UrbanCluster(Base):
    __tablename__ = "urban_clusters"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    city: Mapped[str] = mapped_column(String(100), default="Bhubaneswar")
    state: Mapped[str] = mapped_column(String(100), default="Odisha")
    description: Mapped[str] = mapped_column(Text, default="")
    data_scope: Mapped[str] = mapped_column(String(80), default="representative_weather_point")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    generation_forecasts: Mapped[list["GenerationForecast"]] = relationship(back_populates="cluster")
    injection_forecasts: Mapped[list["InjectionForecast"]] = relationship(back_populates="cluster")

class DataSource(Base):
    __tablename__ = "data_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    classification: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")

class GenerationForecast(Base):
    __tablename__ = "generation_forecasts"
    __table_args__ = (UniqueConstraint("cluster_id", "timestamp", "pv_capacity_kw", name="uq_generation_scenario_time"), Index("ix_generation_cluster_time", "cluster_id", "timestamp"))
    id: Mapped[int] = mapped_column(primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("urban_clusters.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    pv_capacity_kw: Mapped[float] = mapped_column(Float)
    capacity_scenario: Mapped[str] = mapped_column(String(100))
    generation_kw: Mapped[float] = mapped_column(Float)
    energy_kwh: Mapped[float] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(160))
    weather_source: Mapped[str] = mapped_column(String(160))
    data_classification: Mapped[str] = mapped_column(String(80), default="forecast_estimate")
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cluster: Mapped[UrbanCluster] = relationship(back_populates="generation_forecasts")

class InjectionForecast(Base):
    __tablename__ = "injection_forecasts"
    __table_args__ = (UniqueConstraint("cluster_id", "timestamp", "pv_capacity_kw", "consumption_scenario", name="uq_injection_scenario_time"), Index("ix_injection_cluster_time", "cluster_id", "timestamp"))
    id: Mapped[int] = mapped_column(primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("urban_clusters.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    pv_capacity_kw: Mapped[float] = mapped_column(Float)
    capacity_scenario: Mapped[str] = mapped_column(String(100))
    consumption_scenario: Mapped[str] = mapped_column(String(40))
    generation_kw: Mapped[float] = mapped_column(Float)
    local_consumption_kw: Mapped[float] = mapped_column(Float)
    net_injection_kw: Mapped[float] = mapped_column(Float)
    net_energy_kwh: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20))
    consumption_data_type: Mapped[str] = mapped_column(String(80), default="synthetic_assumption")
    calculation_method: Mapped[str] = mapped_column(String(160))
    data_classification: Mapped[str] = mapped_column(String(80), default="scenario_estimate")
    cluster: Mapped[UrbanCluster] = relationship(back_populates="injection_forecasts")

class VariabilityEvent(Base):
    __tablename__ = "variability_events"
    __table_args__ = (Index("ix_event_cluster_time", "cluster_id", "timestamp"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("urban_clusters.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    pv_capacity_kw: Mapped[float] = mapped_column(Float)
    consumption_scenario: Mapped[str] = mapped_column(String(40))
    previous_injection_kw: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_injection_kw: Mapped[float] = mapped_column(Float)
    injection_change_kw: Mapped[float] = mapped_column(Float)
    ramp_rate_kw_per_hour: Mapped[float] = mapped_column(Float)
    classification: Mapped[str] = mapped_column(String(100))
    previous_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    current_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    data_classification: Mapped[str] = mapped_column(String(80), default="scenario_analysis")

class ManagementRecommendation(Base):
    __tablename__ = "management_recommendations"
    id: Mapped[int] = mapped_column(primary_key=True)
    recommendation_code: Mapped[str] = mapped_column(String(80), index=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("urban_clusters.id"), index=True)
    pv_capacity_kw: Mapped[float | None] = mapped_column(Float, nullable=True)
    consumption_scenario: Mapped[str] = mapped_column(String(40))
    category: Mapped[str] = mapped_column(String(120))
    triggering_metric: Mapped[str] = mapped_column(String(120))
    observed_value: Mapped[str] = mapped_column(String(100))
    configured_threshold: Mapped[str] = mapped_column(String(100))
    priority: Mapped[str] = mapped_column(String(20), index=True)
    reason: Mapped[str] = mapped_column(Text)
    suggested_action: Mapped[str] = mapped_column(Text)
    evidence_period: Mapped[str] = mapped_column(String(120))
    advisory_only: Mapped[bool] = mapped_column(Boolean, default=True)
    data_classification: Mapped[str] = mapped_column(String(80), default="scenario_recommendation")

class VariabilityMetric(Base):
    __tablename__ = "variability_metrics"
    __table_args__ = (UniqueConstraint("cluster_id", "pv_capacity_kw", "consumption_scenario", name="uq_variability_metric_scenario"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("urban_clusters.id"), index=True)
    pv_capacity_kw: Mapped[float] = mapped_column(Float)
    capacity_scenario: Mapped[str] = mapped_column(String(100))
    consumption_scenario: Mapped[str] = mapped_column(String(40))
    observations: Mapped[int] = mapped_column()
    mean_net_injection_kw: Mapped[float] = mapped_column(Float)
    max_net_injection_kw: Mapped[float] = mapped_column(Float)
    min_net_injection_kw: Mapped[float] = mapped_column(Float)
    std_net_injection_kw: Mapped[float] = mapped_column(Float)
    max_absolute_ramp_rate_kw_per_hour: Mapped[float] = mapped_column(Float)
    export_interval_pct: Mapped[float] = mapped_column(Float)
    import_interval_pct: Mapped[float] = mapped_column(Float)
    data_classification: Mapped[str] = mapped_column(String(80), default="scenario_analysis")
