"""Timestamp-aware five-minute variability metrics."""
from __future__ import annotations
import pandas as pd
import numpy as np


def _metrics(g: pd.DataFrame, power_col: str, injection_col: str, status_col: str) -> dict:
    g=g.sort_values("timestamp").copy()
    dt=g.timestamp.diff().dt.total_seconds()/3600.0
    dp=g[injection_col].diff()
    dg=g[power_col].diff()
    valid=dt>0
    ramp=dp[valid]/dt[valid]
    return {
      "observations":int(len(g)),
      "mean_generation_kw":float(g[power_col].mean()),
      "max_generation_kw":float(g[power_col].max()),
      "min_generation_kw":float(g[power_col].min()),
      "mean_net_injection_kw":float(g[injection_col].mean()),
      "max_net_injection_kw":float(g[injection_col].max()),
      "min_net_injection_kw":float(g[injection_col].min()),
      "std_generation_kw":float(g[power_col].std(ddof=0)),
      "std_net_injection_kw":float(g[injection_col].std(ddof=0)),
      "max_abs_five_min_generation_change_kw":float(dg.abs().max()) if dg.notna().any() else 0.0,
      "max_abs_five_min_net_injection_change_kw":float(dp.abs().max()) if dp.notna().any() else 0.0,
      "avg_abs_five_min_net_injection_change_kw":float(dp.abs().mean()) if dp.notna().any() else 0.0,
      "max_abs_ramp_rate_kw_per_hour":float(ramp.abs().max()) if ramp.notna().any() else 0.0,
      "export_interval_pct":float((g[status_col]=="EXPORT").mean()*100),
      "import_interval_pct":float((g[status_col]=="IMPORT").mean()*100),
      "balanced_interval_pct":float((g[status_col]=="BALANCED").mean()*100),
      "status_transitions":int((g[status_col]!=g[status_col].shift()).sum()-1),
    }


def build_metrics(df: pd.DataFrame, events: list, scenario_columns: list[str]) -> pd.DataFrame:
    rows=[]
    for keys,g in df.groupby(scenario_columns,dropna=False):
        if not isinstance(keys,tuple): keys=(keys,)
        row=dict(zip(scenario_columns,keys))
        base=_metrics(g,"baseline_generation_kw","baseline_net_injection_kw","baseline_status")
        cloud=_metrics(g,"cloud_adjusted_generation_kw","cloud_net_injection_kw","cloud_status")
        row.update({f"baseline_{k}":v for k,v in base.items()}); row.update({f"cloud_{k}":v for k,v in cloud.items()}); row["mean_generation_reduction_kw"]=float(g["baseline_generation_kw"].mean()-g["cloud_adjusted_generation_kw"].mean()); row["max_generation_reduction_kw"]=float(g["generation_reduction_kw"].max())
        row["cloud_events_affecting_feeder"]=int(g.active_event_count.gt(0).any() and len([e for e in events if e.feeder_id in (None,g.feeder_id.iloc[0])]))
        rows.append(row)
    return pd.DataFrame(rows)


def event_impact_summary(df: pd.DataFrame, event_df: pd.DataFrame, events: list) -> pd.DataFrame:
    rows=[]
    for e in events:
        active=event_df[event_df.event_id==e.event_id][["timestamp","feeder_id"]]
        if active.empty: continue
        scope=df.merge(active,on=["timestamp","feeder_id"],how="inner")
        if scope.empty: continue
        for keys,g in scope.groupby(["feeder_id","pv_scenario_kwp","consumption_scenario"],dropna=False):
            feeder,pv,cons=keys
            dt=g.timestamp.diff().dt.total_seconds()/3600
            ramp=g.cloud_net_injection_kw.diff()/dt
            rows.append({
              "event_id":e.event_id,"feeder_id":feeder,"intensity":e.intensity,"pv_scenario_kwp":pv,"consumption_scenario":cons,
              "observations":len(g),"max_generation_reduction_kw":g.generation_reduction_kw.max(),
              "max_generation_reduction_pct":g.generation_reduction_pct.max(),
              "max_abs_cloud_ramp_kw_per_hour":ramp.abs().max(),
              "min_cloud_net_injection_kw":g.cloud_net_injection_kw.min(),"max_cloud_net_injection_kw":g.cloud_net_injection_kw.max(),
              "status_changes":int(g.status_changed.sum()),"baseline_export_to_import":int(((g.baseline_status=="EXPORT")&(g.cloud_status=="IMPORT")).sum()),
              "baseline_export_to_balanced":int(((g.baseline_status=="EXPORT")&(g.cloud_status=="BALANCED")).sum()),
              "baseline_balanced_to_import":int(((g.baseline_status=="BALANCED")&(g.cloud_status=="IMPORT")).sum()),
            })
    return pd.DataFrame(rows)


def rank_feeders(metrics: pd.DataFrame) -> pd.DataFrame:
    g=metrics.groupby("feeder_id",as_index=False).agg(max_abs_cloud_ramp_kw_per_hour=("cloud_max_abs_ramp_rate_kw_per_hour","max"),max_generation_reduction_kw=("max_generation_reduction_kw","max"),mean_generation_reduction_kw=("mean_generation_reduction_kw","mean"))
    g["impact_score"]=g["max_abs_cloud_ramp_kw_per_hour"]+g["max_generation_reduction_kw"]
    return g.sort_values(["impact_score","max_abs_cloud_ramp_kw_per_hour"],ascending=False).reset_index(drop=True)
