from datetime import datetime
from pydantic import BaseModel, ConfigDict
class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
class ClusterOut(ORMModel):
    id: int
    code: str
    name: str
    city: str
    state: str
    description: str
    data_scope: str
class GenerationOut(ORMModel):
    id: int
    cluster_id: int
    timestamp: datetime
    pv_capacity_kw: float
    capacity_scenario: str
    generation_kw: float
    energy_kwh: float
    method: str
    weather_source: str
    data_classification: str
    retrieved_at: datetime | None
class InjectionOut(ORMModel):
    id: int
    cluster_id: int
    timestamp: datetime
    pv_capacity_kw: float
    capacity_scenario: str
    consumption_scenario: str
    generation_kw: float
    local_consumption_kw: float
    net_injection_kw: float
    net_energy_kwh: float
    status: str
    consumption_data_type: str
    calculation_method: str
    data_classification: str
class EventOut(ORMModel):
    id: int
    cluster_id: int
    timestamp: datetime
    pv_capacity_kw: float
    consumption_scenario: str
    previous_injection_kw: float | None
    current_injection_kw: float
    injection_change_kw: float
    ramp_rate_kw_per_hour: float
    classification: str
    previous_status: str | None
    current_status: str | None
    data_classification: str
class RecommendationOut(ORMModel):
    id: int
    recommendation_code: str
    cluster_id: int
    pv_capacity_kw: float | None
    consumption_scenario: str
    category: str
    triggering_metric: str
    observed_value: str
    configured_threshold: str
    priority: str
    reason: str
    suggested_action: str
    evidence_period: str
    advisory_only: bool
    data_classification: str
class VariabilityMetricOut(ORMModel):
    id: int
    cluster_id: int
    pv_capacity_kw: float
    capacity_scenario: str
    consumption_scenario: str
    observations: int
    mean_net_injection_kw: float
    max_net_injection_kw: float
    min_net_injection_kw: float
    std_net_injection_kw: float
    max_absolute_ramp_rate_kw_per_hour: float
    export_interval_pct: float
    import_interval_pct: float
    data_classification: str
