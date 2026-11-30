from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

def make_plots(ramps, metrics, events, peaks, recs, out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    # 1 variability time series, nine lines
    fig,ax=plt.subplots(figsize=(12,6))
    for key,g in ramps.groupby(["pv_capacity_kw","consumption_scenario"]):
        ax.plot(g.timestamp,g.net_grid_injection_kw,label=f"{key[0]:g} kWp / {key[1]}")
    ax.axhline(0,linewidth=1); ax.set(title="Estimated net injection variability by scenario",ylabel="Net injection (kW)",xlabel="Timestamp (UTC)")
    ax.legend(ncol=3,fontsize=8); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(out/"01_injection_variability_all_scenarios.png",dpi=150); plt.close(fig)
    # 2 ramp time series, 9 lines
    fig,ax=plt.subplots(figsize=(12,6))
    for key,g in ramps.groupby(["pv_capacity_kw","consumption_scenario"]):
        ax.plot(g.timestamp,g.ramp_rate_kw_per_hour,label=f"{key[0]:g} kWp / {key[1]}")
    ax.axhline(0,linewidth=1); ax.set(title="Net injection ramp rate by scenario",ylabel="Ramp rate (kW/hour)",xlabel="Timestamp (UTC)")
    ax.legend(ncol=3,fontsize=8); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(out/"02_ramp_rate_time_series.png",dpi=150); plt.close(fig)
    # 3 positive / negative max ramp comparison
    m=metrics.sort_values(["pv_capacity_kw","consumption_scenario"])
    x=np.arange(len(m)); fig,ax=plt.subplots(figsize=(12,5))
    ax.bar(x-.2,m.max_positive_ramp_rate_kw_per_hour,width=.4,label="Maximum positive")
    ax.bar(x+.2,m.max_negative_ramp_rate_kw_per_hour,width=.4,label="Maximum negative")
    ax.set_xticks(x,[f"{c:g}kW\n{s}" for c,s in zip(m.pv_capacity_kw,m.consumption_scenario)])
    ax.set(title="Positive versus negative ramp-rate extremes",ylabel="Ramp rate (kW/hour)"); ax.legend(); fig.tight_layout(); fig.savefig(out/"03_positive_negative_ramp_comparison.png",dpi=150); plt.close(fig)
    # 4 std dev
    fig,ax=plt.subplots(figsize=(10,5)); ax.bar(x,m.std_net_injection_kw)
    ax.set_xticks(x,[f"{c:g}kW\n{s}" for c,s in zip(m.pv_capacity_kw,m.consumption_scenario)])
    ax.set(title="Net injection standard deviation by scenario",ylabel="Standard deviation (kW)"); fig.tight_layout(); fig.savefig(out/"04_injection_standard_deviation.png",dpi=150); plt.close(fig)
    # 5 max abs ramp
    fig,ax=plt.subplots(figsize=(10,5)); ax.bar(x,m.max_absolute_ramp_rate_kw_per_hour)
    ax.set_xticks(x,[f"{c:g}kW\n{s}" for c,s in zip(m.pv_capacity_kw,m.consumption_scenario)])
    ax.set(title="Maximum absolute ramp rate by scenario",ylabel="Maximum absolute ramp (kW/hour)"); fig.tight_layout(); fig.savefig(out/"05_max_absolute_ramp_rate.png",dpi=150); plt.close(fig)
    # 6 transitions
    fig,ax=plt.subplots(figsize=(10,5)); ax.bar(x,m.export_import_status_transitions)
    ax.set_xticks(x,[f"{c:g}kW\n{s}" for c,s in zip(m.pv_capacity_kw,m.consumption_scenario)])
    ax.set(title="Estimated export/import status transitions",ylabel="Transition count"); fig.tight_layout(); fig.savefig(out/"06_export_import_transitions.png",dpi=150); plt.close(fig)
    # 7 peak net injection by scenario
    p=peaks[peaks.peak_type=="MAX_EXPORT"].copy()
    fig,ax=plt.subplots(figsize=(10,5)); ax.bar(np.arange(len(p)),p.net_injection_kw)
    ax.set_xticks(np.arange(len(p)),[f"{c:g}kW\n{s}" for c,s in zip(p.pv_capacity_kw,p.consumption_scenario)])
    ax.set(title="Maximum estimated net injection by scenario",ylabel="Net injection (kW)"); fig.tight_layout(); fig.savefig(out/"07_peak_injection_comparison.png",dpi=150); plt.close(fig)
    # 8 events timeline
    fig,ax=plt.subplots(figsize=(12,4))
    if len(events):
        y=np.arange(len(events)); ax.scatter(pd.to_datetime(events.timestamp_utc),y,c=np.sign(events.ramp_rate_kw_per_hour))
        ax.set_yticks([])
    else: ax.text(.5,.5,"No events detected at configured thresholds",ha="center",va="center",transform=ax.transAxes)
    ax.set(title="Detected fluctuation events (UTC)",xlabel="Timestamp (UTC)"); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(out/"08_fluctuation_event_timeline.png",dpi=150); plt.close(fig)
    # 9 recommendation priority distribution
    fig,ax=plt.subplots(figsize=(7,5)); counts=recs.priority.value_counts().reindex(["HIGH","MEDIUM","LOW"],fill_value=0)
    ax.bar(counts.index,counts.values); ax.set(title="Recommendation priority distribution",ylabel="Recommendation count"); fig.tight_layout(); fig.savefig(out/"09_recommendation_priority_distribution.png",dpi=150); plt.close(fig)
