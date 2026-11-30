from __future__ import annotations

def explain_selected(row):
    action=row["selected_action"]
    if action == "NO_INTERVENTION":
        return "No intervention was selected because the no-action candidate was the best-scoring feasible candidate among the configured simulated actions."
    before_v=float(row["before_min_voltage_pu"]); after_v=float(row["after_min_voltage_pu"])
    before_p=float(row["before_net_injection_kw"]); after_p=float(row["after_net_injection_kw"])
    if action == "BATTERY_CHARGING":
        return f"Battery charging was selected because the simulated condition changed net injection from {before_p:.3f} kW to {after_p:.3f} kW and changed minimum estimated voltage from {before_v:.4f} pu to {after_v:.4f} pu while remaining feasible."
    if action == "BATTERY_DISCHARGING":
        return f"Battery discharging was selected because the calculated action changed net injection from {before_p:.3f} kW to {after_p:.3f} kW and improved the configured objective while remaining feasible."
    if action == "ACTIVE_POWER_CURTAILMENT":
        return f"PV curtailment was selected because reducing simulated PV export changed net injection from {before_p:.3f} kW to {after_p:.3f} kW and changed minimum estimated voltage from {before_v:.4f} pu to {after_v:.4f} pu while remaining feasible."
    if action == "REACTIVE_POWER_SUPPORT":
        return f"Reactive-power support was selected because the calculated Q change altered the estimated voltage profile from a minimum of {before_v:.4f} pu to {after_v:.4f} pu while respecting the configured inverter capability."
    return f"The combined action was selected because its calculated electrical impact produced the lowest objective score among feasible configured candidates."
