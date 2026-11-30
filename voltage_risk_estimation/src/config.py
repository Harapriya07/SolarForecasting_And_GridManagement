from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json

@dataclass(frozen=True)
class VoltageThresholds:
    normal_min_pu: float
    normal_max_pu: float
    warning_min_pu: float
    warning_max_pu: float
    critical_min_pu: float
    critical_max_pu: float

@dataclass(frozen=True)
class SimulationConfig:
    phase09_output_dir: Path
    phase08_output_dir: Path
    timezone: str
    source_voltage_pu: float
    load_power_factor: float
    pv_power_factor: float
    pv_reactive_support_pu: float
    resolution_minutes: int
    strict_input_validation: bool
    sensitivity: dict
    max_sensitivity_rows: int

def _resolve(base: Path, value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else (base / p).resolve()

def load_config(path: Path) -> SimulationConfig:
    raw = json.loads(path.read_text(encoding='utf-8'))
    # Relative input paths are anchored to the phase project root, not the config directory.
    base = path.parent.parent
    pf_l = float(raw['load_power_factor']); pf_p = float(raw['pv_power_factor'])
    if not (0 < pf_l <= 1 and 0 < pf_p <= 1):
        raise ValueError('Power factors must be > 0 and <= 1.')
    if int(raw['resolution_minutes']) <= 0:
        raise ValueError('resolution_minutes must be positive.')
    return SimulationConfig(
        phase09_output_dir=_resolve(base, raw['phase09_output_dir']),
        phase08_output_dir=_resolve(base, raw['phase08_output_dir']),
        timezone=str(raw['timezone']), source_voltage_pu=float(raw['source_voltage_pu']),
        load_power_factor=pf_l, pv_power_factor=pf_p,
        pv_reactive_support_pu=float(raw.get('pv_reactive_support_pu', 0.0)),
        resolution_minutes=int(raw['resolution_minutes']),
        strict_input_validation=bool(raw.get('strict_input_validation', True)),
        sensitivity=dict(raw['sensitivity']), max_sensitivity_rows=int(raw.get('max_sensitivity_rows', 50000)),
    )

def load_thresholds(path: Path) -> VoltageThresholds:
    r = json.loads(path.read_text(encoding='utf-8'))
    vals = {k: float(r[k]) for k in ('normal_min_pu','normal_max_pu','warning_min_pu','warning_max_pu','critical_min_pu','critical_max_pu')}
    if not (vals['critical_min_pu'] < vals['warning_min_pu'] < vals['normal_min_pu'] < vals['normal_max_pu'] < vals['warning_max_pu'] < vals['critical_max_pu']):
        raise ValueError('Voltage thresholds are not strictly ordered.')
    return VoltageThresholds(**vals)
