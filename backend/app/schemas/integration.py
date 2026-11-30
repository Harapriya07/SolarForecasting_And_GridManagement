
from typing import Any
from pydantic import BaseModel, Field

class DataAvailabilityOut(BaseModel):
    available: dict[str, bool]
    data_root: str

class SummaryOut(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    data_classification: str = "scenario_simulation"

class RowsOut(BaseModel):
    rows: list[dict[str, Any]]
    limit: int
    offset: int
    count: int
    data_classification: str = "scenario_simulation"
