from __future__ import annotations
from .action_models import Action


def _add_reactive(actions, cfg, signs):
    levels = cfg["action"].get("reactive_support_levels_kvar", [])
    for q in levels:
        q = float(q)
        if q == 0:
            continue
        if signs == "positive" and q > 0:
            actions.append(Action(f"QSUP_{q:g}", "REACTIVE_POWER_SUPPORT", {"reactive_power_kvar": q}, ("REACTIVE_POWER_SUPPORT",)))
        elif signs == "negative" and q < 0:
            actions.append(Action(f"QSUP_{q:g}", "REACTIVE_POWER_SUPPORT", {"reactive_power_kvar": q}, ("REACTIVE_POWER_SUPPORT",)))
        elif signs == "both":
            actions.append(Action(f"QSUP_{q:g}", "REACTIVE_POWER_SUPPORT", {"reactive_power_kvar": q}, ("REACTIVE_POWER_SUPPORT",)))


def generate_actions(row, cfg) -> list[Action]:
    """Generate technically relevant candidates while always retaining NO_INTERVENTION.

    Candidate screening is intentional: normal operation does not need every control
    combination evaluated, while voltage/export/import/cloud flags open the controls
    that can physically address that condition. Every generated candidate is still
    fully simulated and recorded, including infeasible candidates.
    """
    action_cfg, battery_cfg = cfg["action"], cfg["battery"]
    flags = str(row.get("operating_condition_flags", row.get("operating_condition", "NORMAL_OPERATION"))).upper().split("|")
    high_v = "HIGH_VOLTAGE_RISK" in flags
    low_v = "LOW_VOLTAGE_RISK" in flags
    export = "HIGH_SOLAR_EXPORT" in flags
    imp = "HIGH_GRID_IMPORT" in flags
    cloud = "CLOUD_GENERATION_DROP" in flags

    actions = [Action("NO_INTERVENTION", "NO_INTERVENTION", {}, ())]

    # Curtailment is relevant to excess solar / high voltage, not low-voltage or import events.
    if high_v or export:
        for pct in action_cfg.get("curtailment_levels_pct", []):
            pct = float(pct)
            if pct > 0:
                actions.append(Action(f"CURTAIL_{pct:g}", "ACTIVE_POWER_CURTAILMENT", {"curtailment_pct": pct}, ("ACTIVE_POWER_CURTAILMENT",)))

    # Battery charging absorbs export; discharging supports import / low voltage.
    if battery_cfg.get("enabled", True):
        if high_v or export:
            for p in action_cfg.get("battery_charge_levels_kw", []):
                p = float(p)
                if p > 0:
                    actions.append(Action(f"BCHG_{p:g}", "BATTERY_CHARGING", {"battery_power_kw": p}, ("BATTERY_CHARGING",)))
        if low_v or imp or cloud:
            for p in action_cfg.get("battery_discharge_levels_kw", []):
                p = float(p)
                if p > 0:
                    actions.append(Action(f"BDIS_{p:g}", "BATTERY_DISCHARGING", {"battery_power_kw": -p}, ("BATTERY_DISCHARGING",)))

    # Reactive absorption generally addresses high voltage; injection generally addresses low voltage.
    if high_v or export:
        _add_reactive(actions, cfg, "positive")
    elif low_v or imp:
        _add_reactive(actions, cfg, "negative")
    elif cloud:
        # Cloud generation drops are primarily an active-power problem; retain both Q directions
        # only if explicitly requested by configuration.
        if action_cfg.get("reactive_support_for_cloud", False):
            _add_reactive(actions, cfg, "both")

    if action_cfg.get("enable_combined_actions", True):
        q_levels = [float(q) for q in action_cfg.get("reactive_support_levels_kvar", []) if float(q) != 0]
        if high_v or export:
            for p in action_cfg.get("battery_charge_levels_kw", []):
                p = float(p)
                if p <= 0: continue
                for q in q_levels:
                    if q > 0:
                        actions.append(Action(f"BCHG_{p:g}_Q_{q:g}", "COMBINED", {"battery_power_kw": p, "reactive_power_kvar": q}, ("BATTERY_CHARGING", "REACTIVE_POWER_SUPPORT")))
            for pct in action_cfg.get("curtailment_levels_pct", []):
                pct = float(pct)
                if pct <= 0: continue
                for q in q_levels:
                    if q > 0:
                        actions.append(Action(f"CURTAIL_{pct:g}_Q_{q:g}", "COMBINED", {"curtailment_pct": pct, "reactive_power_kvar": q}, ("ACTIVE_POWER_CURTAILMENT", "REACTIVE_POWER_SUPPORT")))
        elif low_v or imp:
            for p in action_cfg.get("battery_discharge_levels_kw", []):
                p = float(p)
                if p <= 0: continue
                for q in q_levels:
                    if q < 0:
                        actions.append(Action(f"BDIS_{p:g}_Q_{q:g}", "COMBINED", {"battery_power_kw": -p, "reactive_power_kvar": q}, ("BATTERY_DISCHARGING", "REACTIVE_POWER_SUPPORT")))

    # Remove accidental duplicates while preserving order.
    unique = {}
    for a in actions:
        unique[a.action_id] = a
    return list(unique.values())
