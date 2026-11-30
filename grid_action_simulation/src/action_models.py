from __future__ import annotations
from dataclasses import dataclass, asdict
import math

@dataclass(frozen=True)
class Action:
    action_id: str
    action_type: str
    parameters: dict
    components: tuple[str, ...] = ()
    def flat(self):
        d = {"action_id": self.action_id, "action_type": self.action_type, "components": "+".join(self.components)}
        d.update({f"param_{k}": v for k, v in self.parameters.items()})
        return d

def battery_soc_next(soc: float, power_kw: float, dt_h: float, capacity_kwh: float, charge_eff: float, discharge_eff: float) -> float:
    if capacity_kwh <= 0 or dt_h <= 0: raise ValueError("Battery capacity and timestep must be positive.")
    if not (0 < charge_eff <= 1 and 0 < discharge_eff <= 1): raise ValueError("Battery efficiencies must be in (0,1].")
    if power_kw >= 0:
        return soc + power_kw * dt_h * charge_eff / capacity_kwh
    return soc - (-power_kw) * dt_h / (discharge_eff * capacity_kwh)

def inverter_q_limit(p_kw: float, s_kva: float, min_pf: float) -> float:
    if s_kva <= 0 or not (0 < min_pf <= 1): raise ValueError("Invalid inverter capability inputs.")
    if abs(p_kw) > s_kva + 1e-9: return float("nan")
    q_s = math.sqrt(max(0.0, s_kva**2 - p_kw**2))
    q_pf = abs(p_kw) * math.tan(math.acos(min_pf))
    return min(q_s, q_pf)
