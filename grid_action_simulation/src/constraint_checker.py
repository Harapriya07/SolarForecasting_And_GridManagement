from __future__ import annotations
import math

def check_constraints(action, base, result, battery, constraints, current_soc, next_soc, inverter_p_kw):
    violations=[]
    pct=float(action.parameters.get("curtailment_pct",0.0))
    bp=float(action.parameters.get("battery_power_kw",0.0))
    q=float(action.parameters.get("reactive_power_kvar",0.0))
    if pct < -1e-9 or pct > float(constraints["max_pv_curtailment_pct"])+1e-9: violations.append(f"PV curtailment {pct:g}% exceeds configured limit.")
    if bp > float(constraints["max_battery_charge_power_kw"])+1e-9: violations.append("Battery charging power exceeds hard limit.")
    if bp < -float(constraints["max_battery_discharge_power_kw"])-1e-9: violations.append("Battery discharging power exceeds hard limit.")
    if next_soc < float(battery["min_soc"])-1e-9 or next_soc > float(battery["max_soc"])+1e-9: violations.append(f"Battery SOC {next_soc:.6f} violates configured bounds.")
    if result["pv_after_kw"] < -1e-9: violations.append("PV generation became negative.")
    if len(getattr(action, "components", ())) > int(constraints.get("max_action_count_per_decision", 99)): violations.append("Configured maximum action count per decision exceeded.")
    s=float(constraints["max_inverter_apparent_power_kva"])
    if abs(inverter_p_kw) > s + 1e-9: violations.append("Inverter active power exceeds apparent-power rating.")
    if math.hypot(inverter_p_kw, q) > s + 1e-9: violations.append("Inverter apparent-power limit violated by P/Q combination.")
    qcap = math.sqrt(max(0.0, s*s - inverter_p_kw*inverter_p_kw)) if abs(inverter_p_kw) <= s else -1
    if abs(q) > qcap + 1e-9: violations.append(f"Reactive power {q:g} kvar exceeds inverter Q capability {qcap:.6f} kvar.")
    min_v=float(result["voltage_pu"].min()); max_v=float(result["voltage_pu"].max())
    if min_v < float(constraints["min_voltage_pu"])-1e-9: violations.append(f"Minimum estimated voltage {min_v:.6f} pu below hard limit.")
    if max_v > float(constraints["max_voltage_pu"])+1e-9: violations.append(f"Maximum estimated voltage {max_v:.6f} pu above hard limit.")
    if float(result["battery_energy_kwh"]) < -1e-9: violations.append("Battery energy became negative.")
    return {"status":"FEASIBLE" if not violations else "INFEASIBLE", "violations":violations}
