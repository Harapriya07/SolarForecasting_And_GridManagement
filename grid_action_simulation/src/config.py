from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json

@dataclass(frozen=True)
class Config:
    root: Path
    action: dict
    battery: dict
    constraints: dict
    weights: dict
    simulation: dict
    network: dict
    thresholds: dict

def _resolve(root: Path, value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else (root / p).resolve()

def load_config(root: Path) -> Config:
    root = root.resolve()
    def j(name): return json.loads((root / "config" / name).read_text(encoding="utf-8"))
    sim = j("simulation_config.json")
    network = json.loads(_resolve(root, sim["phase10_network_config"]).read_text(encoding="utf-8"))
    thresholds = json.loads(_resolve(root, sim["phase10_voltage_thresholds"]).read_text(encoding="utf-8"))
    c = j("constraint_config.json")
    b = j("battery_config.json")
    w = j("objective_weights.json")
    if not (0 < b["initial_soc"] <= 1 and 0 <= b["min_soc"] < b["max_soc"] <= 1): raise ValueError("Invalid battery SOC bounds.")
    if not (0 < b["charge_efficiency"] <= 1 and 0 < b["discharge_efficiency"] <= 1): raise ValueError("Invalid battery efficiency.")
    if sum(float(v) for v in w.values()) <= 0: raise ValueError("Objective weights must have positive total weight.")
    for pf in (c["min_inverter_pf"],):
        if not (0 < pf <= 1): raise ValueError("Inverter power factor must be in (0,1].")
    return Config(root, j("action_config.json"), b, c, w, sim, network, thresholds)
