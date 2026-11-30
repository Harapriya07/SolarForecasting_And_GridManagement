from __future__ import annotations
from pathlib import Path
import json, time, shutil
import pandas as pd
from .config import load_config
from .data_loader import load_inputs
from .condition_detector import detect_conditions
from .decision_engine import evaluate
from .validation import validate_outputs
from .explainability import explain_selected


def _write(df, path):
    df.to_csv(path,index=False)

def run(root: Path | None = None):
    root=(root or Path(__file__).resolve().parents[1]).resolve(); start=time.time()
    cfg=load_config(root)
    p10,p9,p9base=load_inputs(root,cfg.simulation)
    # Conditions are detected on terminal-bus Phase-10 rows; join cloud drop first.
    p9drop=p9[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","baseline_generation_kw","cloud_adjusted_generation_kw"]].copy()
    p9drop["cloud_generation_drop_pct"]=p9drop.apply(lambda r: 0.0 if abs(float(r.baseline_generation_kw))<1e-9 else 100*(float(r.baseline_generation_kw)-float(r.cloud_adjusted_generation_kw))/float(r.baseline_generation_kw),axis=1)
    p10=p10.merge(p9drop[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","cloud_generation_drop_pct"]],on=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario"],how="left",validate="many_to_one")
    detected=detect_conditions(p10,cfg.simulation,cfg.thresholds)
    candidates,selected,battery,before_after,decision_points=evaluate(cfg,detected,p9,p9base)
    selected["selected_action"]=selected["action_type"]
    selected["reason_for_selection"]=selected.apply(explain_selected,axis=1)
    violations=candidates[candidates["constraint_status"].eq("INFEASIBLE")].copy()
    violation_cols=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","operating_condition","action_id","action_type","constraint_status","constraint_violations"]
    violations=violations[violation_cols]
    # Decision explanation table.
    explanations=selected[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","operating_condition","action_id","action_type","components","action_parameters","before_min_voltage_pu","after_min_voltage_pu","before_net_injection_kw","after_net_injection_kw","constraint_status","objective_score","reason_for_selection"]].copy()
    # Aggregate impact summary.
    grp=selected.groupby(["feeder_id","pv_scenario_kwp","consumption_scenario","operating_condition","action_type"],dropna=False)
    summary=grp.agg(decisions=("action_id","size"),mean_before_min_voltage_pu=("before_min_voltage_pu","mean"),mean_after_min_voltage_pu=("after_min_voltage_pu","mean"),mean_before_net_injection_kw=("before_net_injection_kw","mean"),mean_after_net_injection_kw=("after_net_injection_kw","mean"),mean_objective_score=("objective_score","mean")).reset_index()
    # Validation.
    report=validate_outputs(candidates,selected,battery)
    if not report["valid"]: raise ValueError("Phase 11 validation failed: " + "; ".join(report["errors"]))
    out=root/"data"/"output"; out.mkdir(parents=True,exist_ok=True)
    vis=root/"visualizations"; vis.mkdir(parents=True,exist_ok=True)
    _write(decision_points, out/"detected_operating_conditions.csv")
    _write(candidates,out/"candidate_action_evaluations.csv")
    _write(selected,out/"selected_grid_actions.csv")
    _write(before_after,out/"before_after_operating_conditions.csv")
    _write(battery,out/"battery_soc_timeseries.csv")
    _write(violations,out/"action_constraint_violations.csv")
    _write(explanations,out/"decision_explanations.csv")
    _write(summary,out/"action_impact_summary.csv")
    metadata={"phase":"11","run_status":"completed","execution_seconds":time.time()-start,"input_files":{"phase09":str((root/cfg.simulation["phase09_output_dir"]).resolve()),"phase10":str((root/cfg.simulation["phase10_output_dir"]).resolve())},"assumptions":{"offline_scenario_decision_support":True,"physical_control":False,"five_feeders_hypothetical":True,"electrical_model":"Phase 10 linearized balanced radial DistFlow screening model"},"scenario_coverage":{"feeders":sorted(detected.feeder_id.unique().tolist()),"pv_scenarios_kwp":sorted(detected.pv_scenario_kwp.dropna().unique().tolist()),"consumption_scenarios":sorted(detected.consumption_scenario.dropna().unique().tolist()),"conditions":sorted(detected.condition.astype(str).unique().tolist())},"row_counts":{"detected":len(decision_points),"candidates":len(candidates),"selected":len(selected),"before_after":len(before_after),"battery":len(battery),"violations":len(violations),"explanations":len(explanations),"summary":len(summary)},"validation":report}
    (out/"decision_engine_validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    (out/"simulation_run_metadata.json").write_text(json.dumps(metadata,indent=2,default=str),encoding="utf-8")
    from . import visualizations
    visualizations.generate(before_after,selected,candidates,battery,violations,vis)
    return report

if __name__ == "__main__": run()
