from __future__ import annotations
import math
import pandas as pd


def reactive_from_pf(p_kw: float, pf: float) -> float:
    if not (0 < pf <= 1): raise ValueError("Power factor must be >0 and <=1.")
    return p_kw * math.tan(math.acos(pf))


def recalculate(network, load_kw: float, pv_kw: float, load_pf: float, pv_pf: float,
                 action: dict, control_bus: str, source_voltage_pu: float = 1.0,
                 battery_power_kw: float = 0.0, reactive_support_kvar: float = 0.0, summary_only: bool = False):
    """Phase-10-equivalent linearized DistFlow with explicit local action injections.

    Positive P/Q means downstream consumption; PV and battery discharge are negative P.
    Positive reactive_support_kvar is reactive absorption; negative is reactive injection.
    """
    curtail_pct = float(action.get("curtailment_pct", 0.0))
    if not 0 <= curtail_pct <= 100: raise ValueError("Curtailment percentage must be in [0,100].")
    pv_after = max(0.0, pv_kw * (1.0 - curtail_pct / 100.0))
    local = {}
    for bus, alloc in network.allocation.items():
        p = load_kw * float(alloc["load_fraction"]) - pv_after * float(alloc["pv_fraction"])
        q = reactive_from_pf(load_kw * float(alloc["load_fraction"]), load_pf) - reactive_from_pf(pv_after * float(alloc["pv_fraction"]), pv_pf)
        local[bus] = {"p_kw": p, "q_kvar": q}
    if control_bus not in local: raise ValueError(f"Control bus {control_bus} is not in feeder allocation.")
    # Battery sign: charging is consumption (+P), discharging is injection (-P).
    local[control_bus]["p_kw"] += float(battery_power_kw)
    # Reactive support sign follows the Phase-10 convention: +Q absorbs, -Q injects.
    local[control_bus]["q_kvar"] += float(reactive_support_kvar)

    downstream = {b: dict(v) for b, v in local.items()}
    for seg in reversed(network.segments):
        if seg.from_bus != "SRC":
            downstream[seg.from_bus]["p_kw"] += downstream[seg.to_bus]["p_kw"]
            downstream[seg.from_bus]["q_kvar"] += downstream[seg.to_bus]["q_kvar"]
    v = network.nominal_voltage_v * source_voltage_pu
    first = network.segments[0].to_bus
    total_p, total_q = downstream[first]["p_kw"], downstream[first]["q_kvar"]
    v -= (network.source_r_ohm * total_p * 1000 + network.source_x_ohm * total_q * 1000) / network.nominal_voltage_v
    rows=[]
    voltages=[]
    for seg in network.segments:
        dp,dq = downstream[seg.to_bus]["p_kw"], downstream[seg.to_bus]["q_kvar"]
        dv = (seg.r_ohm * dp * 1000 + seg.x_ohm * dq * 1000) / network.nominal_voltage_v
        v -= dv
        voltages.append(v/network.nominal_voltage_v)
        rows.append({"bus_id": seg.to_bus, "voltage_v_ll": v, "voltage_pu": v/network.nominal_voltage_v,
                     "voltage_deviation_pct": (v/network.nominal_voltage_v-1.0)*100,
                     "p_downstream_kw": dp, "q_downstream_kvar": dq, "voltage_drop_v": dv})
    if summary_only:
        return {"voltage_pu": pd.Series(voltages), "min_voltage_pu": min(voltages), "max_voltage_pu": max(voltages), "pv_after_kw": pv_after, "net_injection_kw": net_injection(load_kw, pv_after, battery_power_kw), "battery_energy_kwh": 0.0}
    return pd.DataFrame(rows)


def net_injection(load_kw: float, pv_kw: float, battery_power_kw: float) -> float:
    return pv_kw - load_kw - battery_power_kw
