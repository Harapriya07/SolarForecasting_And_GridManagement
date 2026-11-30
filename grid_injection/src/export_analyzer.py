import pandas as pd

def analyze_export(estimates):
    result = estimates.copy()
    result["export_interval_pct"] = (
        result["injection_status"].eq("EXPORT").groupby(
            [result["pv_capacity_kw"], result["consumption_scenario"]]
        ).transform("mean") * 100
    )
    result["import_interval_pct"] = (
        result["injection_status"].eq("IMPORT").groupby(
            [result["pv_capacity_kw"], result["consumption_scenario"]]
        ).transform("mean") * 100
    )
    result["injection_change_kw"] = result.groupby(
        ["pv_capacity_kw", "consumption_scenario"]
    )["net_grid_injection_kw"].diff()
    return result
