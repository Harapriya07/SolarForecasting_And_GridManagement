from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
NOTE="Simulated grid-action evaluation — not physical control."

def _save(fig,path):
    fig.text(0.5,0.01,NOTE,ha="center",fontsize=8); fig.tight_layout(rect=[0,0.03,1,1]); fig.savefig(path,dpi=160); plt.close(fig)

def generate(ba,selected,candidates,battery,violations,out):
    if ba.empty: return
    # 1 voltage comparison
    g=ba.groupby("timestamp").agg(before=("before_voltage_pu","min"),after=("after_voltage_pu","min"))
    fig,ax=plt.subplots(); ax.plot(g.index,g.before,label="Before"); ax.plot(g.index,g.after,label="After"); ax.set_title("Before-versus-after minimum voltage"); ax.set_xlabel("Timestamp"); ax.set_ylabel("Voltage (p.u.)"); ax.legend(); _save(fig,out/"before_after_voltage.png")
    # 2 net injection
    g=ba.groupby("timestamp").agg(before=("before_net_injection_kw","mean"),after=("after_net_injection_kw","mean"))
    fig,ax=plt.subplots(); ax.plot(g.index,g.before,label="Before"); ax.plot(g.index,g.after,label="After"); ax.set_title("Before-versus-after net injection"); ax.set_xlabel("Timestamp"); ax.set_ylabel("Net injection (kW)"); ax.legend(); _save(fig,out/"before_after_net_injection.png")
    # 3 action distribution
    c=selected["action_type"].value_counts(); fig,ax=plt.subplots(); c.plot(kind="bar",ax=ax); ax.set_title("Selected action distribution"); ax.set_xlabel("Action"); ax.set_ylabel("Decision count"); ax.tick_params(axis="x",rotation=35); _save(fig,out/"selected_action_distribution.png")
    # 4 battery SOC
    if not battery.empty:
        fig,ax=plt.subplots();
        for key,g in battery.groupby(["feeder_id","pv_scenario_kwp","consumption_scenario"]): ax.plot(g.timestamp,g.soc,label=f"{key[0]} / {key[1]} kWp / {key[2]}")
        ax.set_title("Battery state of charge"); ax.set_xlabel("Timestamp"); ax.set_ylabel("SOC (fraction)"); ax.legend(fontsize=7); _save(fig,out/"battery_soc_over_time.png")
    # 5 curtailment
    fig,ax=plt.subplots(); selected.groupby("action_type")["curtailed_power_kw"].mean().plot(kind="bar",ax=ax); ax.set_title("PV curtailment impact"); ax.set_xlabel("Selected action"); ax.set_ylabel("Mean curtailed PV (kW)"); ax.tick_params(axis="x",rotation=35); _save(fig,out/"pv_curtailment_impact.png")
    # 6 reactive
    fig,ax=plt.subplots(); selected.groupby("action_type")["reactive_support_kvar"].mean().plot(kind="bar",ax=ax); ax.set_title("Reactive power support impact"); ax.set_xlabel("Selected action"); ax.set_ylabel("Mean Q support (kvar; +Q absorption)"); ax.tick_params(axis="x",rotation=35); _save(fig,out/"reactive_power_support_impact.png")
    # 7 score comparison
    top=candidates.sort_values("objective_score").groupby("action_type").head(1).sort_values("objective_score"); fig,ax=plt.subplots(); ax.bar(top.action_type,top.objective_score); ax.set_title("Best candidate objective score by action type"); ax.set_xlabel("Action type"); ax.set_ylabel("Normalized objective score (lower is better)"); ax.tick_params(axis="x",rotation=35); _save(fig,out/"candidate_action_score_comparison.png")
    # 8 feeder risk reduction
    r=ba.assign(before_risk_num=ba.before_risk.map({"NORMAL":0,"LOW_VOLTAGE_WARNING":1,"HIGH_VOLTAGE_WARNING":1,"LOW_VOLTAGE_CRITICAL":2,"HIGH_VOLTAGE_CRITICAL":2}),after_risk_num=ba.after_risk.map({"NORMAL":0,"LOW_VOLTAGE_WARNING":1,"HIGH_VOLTAGE_WARNING":1,"LOW_VOLTAGE_CRITICAL":2,"HIGH_VOLTAGE_CRITICAL":2})); rr=r.groupby("feeder_id").apply(lambda x:(x.before_risk_num.mean()-x.after_risk_num.mean()),include_groups=False); fig,ax=plt.subplots(); rr.plot(kind="bar",ax=ax); ax.set_title("Feeder-wise simulated risk reduction"); ax.set_xlabel("Feeder"); ax.set_ylabel("Risk severity reduction (index units)"); _save(fig,out/"feeder_simulated_risk_reduction.png")
    # 9 infeasible reasons
    if not violations.empty:
        v=violations["constraint_violations"].str.split(" \\| ").explode().value_counts().head(12); fig,ax=plt.subplots(); v.plot(kind="bar",ax=ax); ax.set_title("Infeasible action counts and reasons"); ax.set_xlabel("Constraint reason"); ax.set_ylabel("Count"); ax.tick_params(axis="x",rotation=45); _save(fig,out/"infeasible_action_counts.png")
