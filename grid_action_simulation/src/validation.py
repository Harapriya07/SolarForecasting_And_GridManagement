from __future__ import annotations
import math
import pandas as pd

def validate_outputs(candidates: pd.DataFrame, selected: pd.DataFrame, battery: pd.DataFrame) -> dict:
    errors=[]; warnings=[]
    key=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","operating_condition"]
    if "condition" in candidates.columns and "condition" in selected.columns:
        key.insert(4, "condition")
    if candidates.duplicated(key+['action_id']).any(): errors.append("Duplicate candidate records.")
    if selected.duplicated(key).any(): errors.append("Duplicate selected decision points.")
    if (candidates["pv_after_kw"] < -1e-9).any(): errors.append("Negative PV generation in candidate results.")
    if not candidates.empty and (candidates["feasible"].eq(True) & ~candidates["constraint_status"].eq("FEASIBLE")).any(): errors.append("Feasibility boolean/status mismatch.")
    if not selected.empty:
        if selected["constraint_status"].ne("FEASIBLE").any():
            # NO_INTERVENTION may be the explicit fallback when no active candidate is feasible.
            bad = selected[(selected["constraint_status"] != "FEASIBLE") & (selected["action_type"] != "NO_INTERVENTION")] if "action_type" in selected else selected
            if not bad.empty: errors.append("Selected non-baseline action is infeasible.")
        if not selected.duplicated(key).any() and not candidates.duplicated(key+["action_id"]).any():
            refs = candidates[key+["action_id","constraint_status"]].rename(columns={"constraint_status":"candidate_constraint_status"})
            merged=selected.merge(refs, on=key+["action_id"], how="left", validate="one_to_one")
            if merged["candidate_constraint_status"].isna().any(): errors.append("Selected action not found among evaluated candidates.")
            elif ((merged["action_type"] != "NO_INTERVENTION") & merged["candidate_constraint_status"].ne("FEASIBLE")).any(): errors.append("Selected non-baseline action is infeasible.")
    if not battery.empty:
        if ((battery["soc"] < -1e-9) | (battery["soc"] > 1+1e-9)).any(): errors.append("Battery SOC outside [0,1].")
    finite_cols=[c for c in ["objective_score","after_min_voltage_pu","after_max_voltage_pu"] if c in candidates]
    for c in finite_cols:
        if not candidates[c].map(math.isfinite).all(): errors.append(f"Non-finite values in {c}.")
    return {"valid":not errors,"errors":errors,"warnings":warnings,"candidate_rows":len(candidates),"selected_rows":len(selected),"battery_rows":len(battery)}
