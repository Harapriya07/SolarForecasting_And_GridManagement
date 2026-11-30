from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Paths:
    phase_dir: Path
    project_root: Path
    config_file: Path
    output_dir: Path
    visualization_dir: Path


def get_paths() -> Paths:
    phase_dir = Path(__file__).resolve().parents[1]
    return Paths(
        phase_dir=phase_dir,
        project_root=phase_dir.parent,
        config_file=phase_dir / "config" / "feeder_config.json",
        output_dir=phase_dir / "data" / "output",
        visualization_dir=phase_dir / "visualizations",
    )


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    validate_config(cfg)
    return cfg


def validate_config(cfg: dict[str, Any]) -> None:
    required = {"engine", "consumption", "feeders"}
    missing = required - cfg.keys()
    if missing:
        raise ValueError(f"Configuration missing sections: {sorted(missing)}")
    feeders = cfg["feeders"]
    if not isinstance(feeders, list) or not feeders:
        raise ValueError("feeders must be a non-empty list")
    ids = set()
    for feeder in feeders:
        fid = feeder.get("feeder_id")
        if not fid or fid in ids:
            raise ValueError(f"Invalid or duplicate feeder_id: {fid}")
        ids.add(fid)
        if feeder.get("households", 0) < 0 or feeder.get("rooftops", 0) < 0:
            raise ValueError(f"Negative household/rooftop count for {fid}")
        factor = float(feeder.get("adoption_factor", -1))
        if not 0 <= factor <= 1:
            raise ValueError(f"adoption_factor for {fid} must be between 0 and 1")
        capacities = feeder.get("capacity_distribution_kwp", [])
        if any(float(x) <= 0 for x in capacities):
            raise ValueError(f"All configured capacities for {fid} must be positive")
    if float(cfg["engine"]["reference_pv_capacity_kwp"]) <= 0:
        raise ValueError("reference_pv_capacity_kwp must be positive")
    profiles = cfg["consumption"]["hourly_profile"]
    if len(profiles) != 24 or any(float(x) < 0 for x in profiles):
        raise ValueError("hourly_profile must contain 24 non-negative values")
    if not abs(sum(map(float, profiles)) - 1.0) < 1e-9:
        raise ValueError("hourly_profile must sum to 1.0")
