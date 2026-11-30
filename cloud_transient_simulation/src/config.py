"""Configuration loading and validation for Phase 09."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
from typing import Any

@dataclass(frozen=True)
class SimulationConfig:
    phase08_output_dir: Path
    simulation_date: str
    timezone: str
    resolution_minutes: int
    window_hours: int
    balance_tolerance_kw: float
    cloud_seed: int
    output_decimals: int
    strict_input_validation: bool
    pv_capacity_scenarios_kwp: tuple[float, ...]
    consumption_scenarios: tuple[str, ...]
    cloud_model: dict[str, Any]

@dataclass(frozen=True)
class CloudEvent:
    event_id: str
    feeder_id: str | None
    start_time: str
    duration_minutes: int
    intensity: str
    seed: int | None = None


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_config(config_path: Path) -> SimulationConfig:
    raw = load_json(config_path)
    sc = raw["scenario_selection"]
    cm = raw["cloud_model"]
    cfg = SimulationConfig(
        phase08_output_dir=(config_path.parent.parent / raw["phase08_output_dir"]).resolve(),
        simulation_date=str(raw["simulation_date"]),
        timezone=str(raw["timezone"]),
        resolution_minutes=int(raw["resolution_minutes"]),
        window_hours=int(raw["window_hours"]),
        balance_tolerance_kw=float(raw["balance_tolerance_kw"]),
        cloud_seed=int(raw["cloud_seed"]),
        output_decimals=int(raw["output_decimals"]),
        strict_input_validation=bool(raw.get("strict_input_validation", True)),
        pv_capacity_scenarios_kwp=tuple(float(x) for x in sc["pv_capacity_scenarios_kwp"]),
        consumption_scenarios=tuple(str(x) for x in sc["consumption_scenarios"]),
        cloud_model=cm,
    )
    if cfg.resolution_minutes <= 0 or 60 % cfg.resolution_minutes != 0:
        raise ValueError("resolution_minutes must be a positive divisor of 60.")
    if cfg.window_hours <= 0:
        raise ValueError("window_hours must be positive.")
    if cfg.balance_tolerance_kw < 0:
        raise ValueError("balance_tolerance_kw cannot be negative.")
    return cfg


def load_cloud_events(path: Path) -> list[CloudEvent]:
    raw = load_json(path)
    events=[]
    seen=set()
    for item in raw.get("events", []):
        e=CloudEvent(
            event_id=str(item["event_id"]),
            feeder_id=item.get("feeder_id"),
            start_time=str(item["start_time"]),
            duration_minutes=int(item["duration_minutes"]),
            intensity=str(item["intensity"]).upper(),
            seed=None if item.get("seed") is None else int(item["seed"]),
        )
        if e.event_id in seen:
            raise ValueError(f"Duplicate cloud event_id: {e.event_id}")
        seen.add(e.event_id)
        if e.duration_minutes <= 0:
            raise ValueError(f"Cloud event {e.event_id} duration must be positive.")
        if e.intensity not in {"LOW","MEDIUM","HIGH"}:
            raise ValueError(f"Unsupported cloud intensity: {e.intensity}")
        events.append(e)
    return events
