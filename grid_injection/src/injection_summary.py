import pandas as pd

GROUPS = ["pv_capacity_kw", "pv_capacity_scenario", "consumption_scenario"]

def build_summary(estimates):
    rows = []
    for keys, group in estimates.groupby(GROUPS, dropna=False):
        export_energy = group.loc[group.net_grid_injection_kw > 0, "net_grid_energy_kwh"].sum()
        import_energy = -group.loc[group.net_grid_injection_kw < 0, "net_grid_energy_kwh"].sum()
        rows.append({
            **dict(zip(GROUPS, keys)),
            "total_pv_energy_kwh": group["pv_energy_kwh"].sum(),
            "total_local_consumption_energy_kwh": group["local_consumption_energy_kwh"].sum(),
            "net_grid_energy_kwh": group["net_grid_energy_kwh"].sum(),
            "gross_estimated_export_energy_kwh": export_energy,
            "gross_estimated_import_energy_kwh": import_energy,
            "max_estimated_export_power_kw": max(0.0, group["net_grid_injection_kw"].max()),
            "max_estimated_import_power_kw": max(0.0, -group["net_grid_injection_kw"].min()),
            "average_net_grid_injection_kw": group["net_grid_injection_kw"].mean(),
            "export_intervals": int((group["injection_status"] == "EXPORT").sum()),
            "import_intervals": int((group["injection_status"] == "IMPORT").sum()),
            "balanced_intervals": int((group["injection_status"] == "BALANCED").sum()),
            "total_intervals": len(group),
        })
    return pd.DataFrame(rows)
