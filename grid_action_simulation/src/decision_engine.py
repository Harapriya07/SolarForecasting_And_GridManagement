from __future__ import annotations
import pandas as pd
import numpy as np
from .action_generator import generate_actions
from .action_models import battery_soc_next
from .constraint_checker import check_constraints
from .electrical_recalculation import recalculate, net_injection
from .objective_function import score_candidate, risk_from_pu


class Segment:
    def __init__(self, feeder_id, from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km):
        self.feeder_id=feeder_id; self.from_bus=from_bus; self.to_bus=to_bus
        self.length_km=float(length_km); self.r_ohm_per_km=float(r_ohm_per_km); self.x_ohm_per_km=float(x_ohm_per_km)
    @property
    def r_ohm(self): return self.length_km*self.r_ohm_per_km
    @property
    def x_ohm(self): return self.length_km*self.x_ohm_per_km


class Network:
    def __init__(self, feeder_id, model, cfg):
        self.feeder_id=feeder_id
        self.nominal_voltage_v=float(model["nominal_voltage_kv_ll"])*1000
        self.source_voltage_pu=float(model["source_voltage_pu"])
        self.source_r_ohm=float(model["source_impedance_ohm"]["r"])
        self.source_x_ohm=float(model["source_impedance_ohm"]["x"])
        self.segments=tuple(Segment(feeder_id,s["from_bus"],s["to_bus"],s["length_km"],s["r_ohm_per_km"],s["x_ohm_per_km"]) for s in cfg["segments"])
        self.allocation=cfg["bus_allocation"]


def load_networks(raw):
    return {fid:Network(fid,raw["model"],cfg) for fid,cfg in raw["feeders"].items()}


def _risk(v, t): return risk_from_pu(float(v),t)


def _action_parameters(action):
    p=dict(action.parameters)
    return p, float(p.get("battery_power_kw",0.0)), float(p.get("reactive_power_kvar",0.0))


def _aggregate_decision_points(p10: pd.DataFrame) -> pd.DataFrame:
    """Collapse four Phase-10 bus rows into one terminal decision point per condition."""
    keys=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","condition"]
    records=[]
    for key,g in p10.groupby(keys, sort=True, observed=True):
        terminal = g[g["bus_id"].astype(str).eq("B4")]
        row = terminal.iloc[0] if not terminal.empty else g.iloc[-1]
        flags=[]
        for c in ["high_voltage_risk","low_voltage_risk","high_solar_export","high_grid_import","cloud_generation_drop"]:
            if c in g.columns and bool(g[c].any()): flags.append(c.upper())
        # Use canonical names rather than dataframe column names.
        mapping={"HIGH_VOLTAGE_RISK":"HIGH_VOLTAGE_RISK","LOW_VOLTAGE_RISK":"LOW_VOLTAGE_RISK","HIGH_SOLAR_EXPORT":"HIGH_SOLAR_EXPORT","HIGH_GRID_IMPORT":"HIGH_GRID_IMPORT","CLOUD_GENERATION_DROP":"CLOUD_GENERATION_DROP"}
        flags=[mapping[x] for x in flags]
        r=row.to_dict()
        r["operating_condition_flags"]="|".join(flags) if flags else "NORMAL_OPERATION"
        r["condition_priority"]=("VOLTAGE_CRITICAL" if any(x in flags for x in ("HIGH_VOLTAGE_RISK","LOW_VOLTAGE_RISK")) else
                                  "EXPORT" if "HIGH_SOLAR_EXPORT" in flags else
                                  "IMPORT" if "HIGH_GRID_IMPORT" in flags else
                                  "CLOUD" if "CLOUD_GENERATION_DROP" in flags else "NORMAL")
        records.append(r)
    out=pd.DataFrame(records)
    if out.empty: raise ValueError("No Phase 10 decision points available.")
    return out.sort_values(keys).reset_index(drop=True)


def evaluate(cfg, p10: pd.DataFrame, p9: pd.DataFrame, p9base: pd.DataFrame):
    thresholds=cfg.thresholds; networks=load_networks(cfg.network)
    dt_h=float(cfg.simulation["resolution_minutes"])/60.0
    p9m=p9[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","baseline_generation_kw","cloud_adjusted_generation_kw","consumption_kw","baseline_net_injection_kw","cloud_net_injection_kw"]].copy()
    denom=p9m["baseline_generation_kw"].abs()
    p9m["cloud_generation_drop_pct"]=np.where(denom>1e-9,100*(p9m["baseline_generation_kw"]-p9m["cloud_adjusted_generation_kw"])/denom,0.0)
    p10=p10.merge(p9m[["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","cloud_generation_drop_pct","baseline_generation_kw","cloud_adjusted_generation_kw","consumption_kw"]],on=["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario"],how="left",validate="many_to_one")
    if p10[["baseline_generation_kw","cloud_adjusted_generation_kw","consumption_kw"]].isna().any().any():
        raise ValueError("Phase 09/10 alignment failed: missing generation/consumption values for Phase 10 records.")

    d=_aggregate_decision_points(p10)
    # The output condition table is also the decision-point table; this prevents a huge
    # bus-level duplicate condition export while retaining all feeder/scenario dimensions.
    candidate_rows=[]; selected_rows=[]; battery_rows=[]
    series_cols=["feeder_id","pv_scenario_kwp","consumption_scenario","condition"]

    for _,group in d.groupby(series_cols, sort=True, observed=True):
        soc=float(cfg.battery["initial_soc"])
        for _,row in group.sort_values("timestamp").iterrows():
            network=networks[str(row.feeder_id)]
            load_kw=float(row["load_kw"]); pv_kw=float(row["pv_generation_kw"])
            pf_load=float(cfg.simulation.get("load_power_factor",0.95)); pf_pv=float(cfg.simulation.get("pv_power_factor",1.0))
            base_result=recalculate(network,load_kw,pv_kw,pf_load,pf_pv,{},cfg.action["control_bus_id"],source_voltage_pu=float(cfg.simulation.get("source_voltage_pu",network.source_voltage_pu)),summary_only=True)
            base_min=float(base_result["min_voltage_pu"]); base_max=float(base_result["max_voltage_pu"])
            base_net=net_injection(load_kw,pv_kw,0.0)
            actions=generate_actions(row,{"action":cfg.action,"battery":cfg.battery})
            evaluated=[]
            for action in actions:
                params,bp,q=_action_parameters(action)
                next_soc=battery_soc_next(soc,bp,dt_h,float(cfg.battery["energy_capacity_kwh"]),float(cfg.battery["charge_efficiency"]),float(cfg.battery["discharge_efficiency"]))
                res=recalculate(network,load_kw,pv_kw,pf_load,pf_pv,params,cfg.action["control_bus_id"],source_voltage_pu=float(cfg.simulation.get("source_voltage_pu",network.source_voltage_pu)),battery_power_kw=bp,reactive_support_kvar=q,summary_only=True)
                min_v=float(res["min_voltage_pu"]); max_v=float(res["max_voltage_pu"]); pv_after=float(res["pv_after_kw"])
                res["battery_energy_kwh"] = next_soc * float(cfg.battery["energy_capacity_kwh"])
                check=check_constraints(action,row,res,cfg.battery,cfg.constraints,soc,next_soc,pv_after)
                after_net=float(res["net_injection_kw"])
                score,terms=score_candidate(base_min,min_v,base_net,after_net,action,soc,next_soc,cfg.weights,thresholds)
                rec={"timestamp":row.timestamp,"feeder_id":row.feeder_id,"pv_scenario_kwp":float(row.pv_scenario_kwp),"consumption_scenario":row.consumption_scenario,"condition":row.condition,"operating_condition":row.operating_condition_flags,"condition_priority":row.condition_priority,"action_id":action.action_id,"action_type":action.action_type,"components":"+".join(action.components),"action_parameters":str(params),"before_min_voltage_pu":base_min,"before_max_voltage_pu":base_max,"after_min_voltage_pu":min_v,"after_max_voltage_pu":max_v,"before_net_injection_kw":base_net,"after_net_injection_kw":after_net,"original_generation_kw":pv_kw,"pv_after_kw":pv_after,"curtailed_power_kw":pv_kw-pv_after,"battery_power_kw":bp,"current_soc":soc,"next_soc":next_soc,"reactive_support_kvar":q,"curtailment_pct":float(params.get("curtailment_pct",0.0)),"objective_score":score,"feasible":check["status"]=="FEASIBLE","constraint_status":check["status"],"constraint_violations":" | ".join(check["violations"]),"after_min_risk":_risk(min_v,thresholds),"after_max_risk":_risk(max_v,thresholds)}
                rec.update({f"objective_{k}":v for k,v in terms.items()}); candidate_rows.append(rec); evaluated.append(rec)
            feasible=[x for x in evaluated if x["feasible"]]
            no_action=next(x for x in evaluated if x["action_type"]=="NO_INTERVENTION")
            chosen=min(feasible,key=lambda x:x["objective_score"]) if feasible else no_action
            selected_rows.append(chosen.copy())
            selected_bp=float(chosen["battery_power_kw"]); selected_next_soc=float(chosen["next_soc"])
            battery_rows.append({"timestamp":row.timestamp,"feeder_id":row.feeder_id,"pv_scenario_kwp":float(row.pv_scenario_kwp),"consumption_scenario":row.consumption_scenario,"condition":row.condition,"operating_condition":row.operating_condition_flags,"soc_before":soc,"soc":selected_next_soc,"battery_power_kw":selected_bp,"charging_power_kw":max(0,selected_bp),"discharging_power_kw":max(0,-selected_bp),"energy_kwh":selected_next_soc*float(cfg.battery["energy_capacity_kwh"])})
            soc=selected_next_soc

    candidates=pd.DataFrame(candidate_rows); selected=pd.DataFrame(selected_rows); battery=pd.DataFrame(battery_rows)
    if selected.empty: raise ValueError("No decision points were produced from Phase 10 input.")

    # Full bus profiles are generated only for selected actions, not every candidate.
    ba=[]
    p10_index=p10.set_index(["timestamp","feeder_id","pv_scenario_kwp","consumption_scenario","condition"]).sort_index()
    for _,r in selected.iterrows():
        source=p10_index.loc[(r.timestamp,r.feeder_id,r.pv_scenario_kwp,r.consumption_scenario,r.condition)]
        if isinstance(source,pd.DataFrame): source=source[source["bus_id"].astype(str).eq(cfg.action["control_bus_id"])].iloc[0]
        net=networks[str(r.feeder_id)]
        before=recalculate(net,float(source.load_kw),float(source.pv_generation_kw),float(cfg.simulation.get("load_power_factor",0.95)),float(cfg.simulation.get("pv_power_factor",1.0)),{},cfg.action["control_bus_id"],source_voltage_pu=float(cfg.simulation.get("source_voltage_pu",net.source_voltage_pu)))
        after=recalculate(net,float(source.load_kw),float(source.pv_generation_kw),float(cfg.simulation.get("load_power_factor",0.95)),float(cfg.simulation.get("pv_power_factor",1.0)),{"curtailment_pct":r["curtailment_pct"]},cfg.action["control_bus_id"],source_voltage_pu=float(cfg.simulation.get("source_voltage_pu",net.source_voltage_pu)),battery_power_kw=r["battery_power_kw"],reactive_support_kvar=r["reactive_support_kvar"])
        for bus in before.bus_id:
            br=before[before.bus_id==bus].iloc[0]; ar=after[after.bus_id==bus].iloc[0]
            ba.append({"timestamp":r.timestamp,"feeder_id":r.feeder_id,"bus_id":bus,"pv_scenario_kwp":r.pv_scenario_kwp,"consumption_scenario":r.consumption_scenario,"condition":r.condition,"operating_condition":r.operating_condition,"selected_action":r.action_type,"before_voltage_pu":br.voltage_pu,"after_voltage_pu":ar.voltage_pu,"before_voltage_v_ll":br.voltage_v_ll,"after_voltage_v_ll":ar.voltage_v_ll,"before_net_injection_kw":r.before_net_injection_kw,"after_net_injection_kw":r.after_net_injection_kw,"before_generation_kw":source.pv_generation_kw,"after_generation_kw":r.pv_after_kw,"consumption_kw":source.load_kw,"before_risk":_risk(br.voltage_pu,thresholds),"after_risk":_risk(ar.voltage_pu,thresholds),"voltage_change_pu":ar.voltage_pu-br.voltage_pu})
    return candidates,selected,battery,pd.DataFrame(ba),d
