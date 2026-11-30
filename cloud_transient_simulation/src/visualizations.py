"""Presentation-quality Phase 09 plots."""
from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

NOTE="Synthetic cloud-transient simulation — not measured telemetry."

def _save(fig,path):
    fig.text(0.01,0.01,NOTE,fontsize=8); fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(path,dpi=160); plt.close(fig)

def make_plots(df,event_df,metrics,event_summary,out_dir):
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    # One representative consumption scenario per PV scenario for readable feeder comparisons.
    for pv in sorted(df.pv_scenario_kwp.unique()):
        sub=df[(df.pv_scenario_kwp==pv)&(df.consumption_scenario=="MEDIUM")]
        fig,ax=plt.subplots(figsize=(11,6))
        for feeder,g in sub.groupby("feeder_id"):
            ax.plot(g.timestamp,g.baseline_generation_kw,label=f"{feeder} baseline")
            ax.plot(g.timestamp,g.cloud_adjusted_generation_kw,linestyle="--",label=f"{feeder} cloud")
        ax.set_title(f"Baseline vs cloud-adjusted generation — {pv:g} kWp PV scenario")
        ax.set_ylabel("Generation (kW)"); ax.set_xlabel("Local time"); ax.legend(ncol=2,fontsize=8); ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        _save(fig,out_dir/f"generation_baseline_vs_cloud_{pv:g}kwp.png")
    fig,ax=plt.subplots(figsize=(11,4.5))
    for feeder,g in df.groupby("feeder_id"):
        gg=g[g.consumption_scenario=="MEDIUM"].drop_duplicates(["timestamp","feeder_id"])
        ax.plot(gg.timestamp,gg.cloud_attenuation_factor,label=feeder)
    ax.set_ylim(-0.02,1.02); ax.set_ylabel("Attenuation factor (0–1)"); ax.set_xlabel("Local time"); ax.set_title("Synthetic cloud attenuation profile"); ax.legend(); ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); _save(fig,out_dir/"cloud_attenuation_profile.png")
    pv=sorted(df.pv_scenario_kwp.unique())[0]
    sub=df[(df.pv_scenario_kwp==pv)&(df.consumption_scenario=="MEDIUM")]
    fig,ax=plt.subplots(figsize=(11,6))
    for feeder,g in sub.groupby("feeder_id"):
        ax.plot(g.timestamp,g.baseline_net_injection_kw,label=f"{feeder} baseline")
        ax.plot(g.timestamp,g.cloud_net_injection_kw,linestyle="--",label=f"{feeder} cloud")
    ax.axhline(0,linewidth=0.8); ax.set_title(f"Baseline vs cloud-adjusted net injection — {pv:g} kWp / MEDIUM"); ax.set_ylabel("Net injection (kW)"); ax.set_xlabel("Local time"); ax.legend(ncol=2,fontsize=8); ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); _save(fig,out_dir/"net_injection_baseline_vs_cloud.png")
    fig,ax=plt.subplots(figsize=(10,5))
    x=metrics.groupby("feeder_id")["cloud_max_abs_ramp_rate_kw_per_hour"].max().sort_values(ascending=False); x.plot(kind="bar",ax=ax); ax.set_title("Maximum absolute five-minute ramp-rate comparison"); ax.set_ylabel("Ramp rate (kW/hour)"); ax.set_xlabel("Feeder"); _save(fig,out_dir/"five_minute_ramp_rate_comparison.png")
    if not event_summary.empty:
        x=event_summary.groupby("feeder_id")["max_generation_reduction_kw"].max().sort_values(ascending=False); fig,ax=plt.subplots(figsize=(9,5)); x.plot(kind="bar",ax=ax); ax.set_title("Maximum simulated cloud-event generation reduction"); ax.set_ylabel("Reduction (kW)"); ax.set_xlabel("Feeder"); _save(fig,out_dir/"cloud_event_impact_by_feeder.png")
    status=sub.groupby(["feeder_id","cloud_status"]).size().unstack(fill_value=0); fig,ax=plt.subplots(figsize=(9,5)); status.plot(kind="bar",stacked=True,ax=ax); ax.set_title("EXPORT / IMPORT / BALANCED status distribution"); ax.set_ylabel("Five-minute intervals"); ax.set_xlabel("Feeder"); _save(fig,out_dir/"status_transitions_distribution.png")
    intensity=event_summary.groupby("intensity")["max_generation_reduction_pct"].mean().reindex(["LOW","MEDIUM","HIGH"]).dropna(); fig,ax=plt.subplots(figsize=(8,5)); intensity.plot(kind="bar",ax=ax); ax.set_title("Generation reduction percentage by cloud intensity"); ax.set_ylabel("Maximum reduction (%)"); ax.set_xlabel("Cloud intensity"); _save(fig,out_dir/"generation_reduction_by_intensity.png")
