from pathlib import Path
import pandas as pd
import numpy as np

REQUIRED = [
    "timestamp", "pv_generation_kw", "pv_capacity_kw", "pv_capacity_scenario",
    "consumption_scenario", "local_consumption_kw", "net_grid_injection_kw",
    "interval_hours", "injection_status", "consumption_data_type"
]
GROUP = ["pv_capacity_kw", "pv_capacity_scenario", "consumption_scenario"]

def load_and_validate(path):
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    if df["timestamp"].isna().any():
        raise ValueError("Invalid or missing timestamps found.")
    numeric = ["pv_generation_kw", "pv_capacity_kw", "local_consumption_kw",
               "net_grid_injection_kw", "interval_hours"]
    for c in numeric:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if df[numeric].isna().any().any():
        raise ValueError("Missing or non-numeric values in required numeric columns.")
    if (df["pv_capacity_kw"] <= 0).any() or (df["interval_hours"] <= 0).any():
        raise ValueError("PV capacity and interval_hours must be positive.")
    if (df["pv_generation_kw"] < 0).any() or (df["local_consumption_kw"] < 0).any():
        raise ValueError("Generation and consumption must be non-negative.")
    err = (df["pv_generation_kw"] - df["local_consumption_kw"] - df["net_grid_injection_kw"]).abs()
    if (err > 1e-8).any():
        raise ValueError("Net injection does not equal generation minus consumption.")
    if df.duplicated(GROUP + ["timestamp"]).any():
        raise ValueError("Duplicate timestamp within a scenario group.")
    df = df.sort_values(GROUP + ["timestamp"]).reset_index(drop=True)
    counts = df.groupby(GROUP, dropna=False).size()
    if len(counts) != 9:
        raise ValueError(f"Expected 9 scenario combinations; found {len(counts)}.")
    for key, g in df.groupby(GROUP, dropna=False):
        ts = g["timestamp"].sort_values()
        deltas = ts.diff().dropna().dt.total_seconds()/3600
        if len(deltas) and (deltas <= 0).any():
            raise ValueError(f"Non-increasing timestamps in scenario {key}.")
        if len(deltas) and deltas.nunique() != 1:
            raise ValueError(f"Irregular timestamp interval in scenario {key}.")
    return df

def _longest_run(g, status):
    mask = g["injection_status"].eq(status).to_numpy()
    best = cur = 0
    start = best_start = None
    for i, val in enumerate(mask):
        if val:
            if cur == 0: start = i
            cur += 1
            if cur > best: best, best_start = cur, start
        else:
            cur = 0
    if best == 0: return 0, None, None
    return best, g.iloc[best_start]["timestamp"], g.iloc[best_start+best-1]["timestamp"]

def analyze(df, cfg):
    metric_rows, ramp_parts, event_rows, peak_rows = [], [], [], []
    tol = float(cfg["classification_tolerance_kw"])
    for key, g0 in df.groupby(GROUP, dropna=False, sort=True):
        g = g0.sort_values("timestamp").copy().reset_index(drop=True)
        dt = g["timestamp"].diff().dt.total_seconds()/3600
        change = g["net_grid_injection_kw"].diff()
        ramp = change / dt
        g["elapsed_hours"] = dt
        g["injection_change_kw_calc"] = change
        g["ramp_rate_kw_per_hour"] = ramp
        # Reclassify from the numeric signal, independently of upstream status.
        status = np.where(g["net_grid_injection_kw"] > tol, "EXPORT",
                 np.where(g["net_grid_injection_kw"] < -tol, "IMPORT", "BALANCED"))
        g["calculated_status"] = status
        ramp_parts.append(g)
        s = g["net_grid_injection_kw"]
        valid_ramp = ramp.dropna()
        exports = int((status == "EXPORT").sum())
        imports = int((status == "IMPORT").sum())
        transitions = int(pd.Series(status).ne(pd.Series(status).shift()).iloc[1:].sum())
        metric_rows.append({
            "pv_capacity_kw": key[0], "pv_capacity_scenario": key[1],
            "consumption_scenario": key[2], "observations": len(g),
            "mean_net_injection_kw": s.mean(), "max_net_injection_kw": s.max(),
            "min_net_injection_kw": s.min(), "injection_range_kw": s.max()-s.min(),
            "std_net_injection_kw": s.std(ddof=0),
            "mean_absolute_injection_change_kw": change.abs().mean(),
            "max_absolute_ramp_rate_kw_per_hour": valid_ramp.abs().max() if len(valid_ramp) else np.nan,
            "max_positive_ramp_rate_kw_per_hour": valid_ramp.max() if len(valid_ramp) else np.nan,
            "max_negative_ramp_rate_kw_per_hour": valid_ramp.min() if len(valid_ramp) else np.nan,
            "export_interval_pct": 100*exports/len(g), "import_interval_pct": 100*imports/len(g),
            "export_import_status_transitions": transitions
        })
        for i in range(1, len(g)):
            r = ramp.iloc[i]
            ch = change.iloc[i]
            reasons = []
            if abs(r) >= float(cfg["ramp_rate_threshold_kw_per_hour"]):
                reasons.append("RAMP_RATE_THRESHOLD")
            if abs(ch) >= float(cfg["sudden_change_threshold_kw"]):
                reasons.append("SUDDEN_CHANGE_THRESHOLD")
            if abs(r) >= float(cfg["large_absolute_ramp_threshold_kw_per_hour"]):
                reasons.append("LARGE_ABSOLUTE_RAMP")
            prev_status, curr_status = status[i-1], status[i]
            if prev_status != curr_status and {prev_status, curr_status} == {"EXPORT","IMPORT"}:
                reasons.append("EXPORT_IMPORT_TRANSITION")
            if reasons:
                event_rows.append({
                    "timestamp_utc": g.loc[i,"timestamp"], "pv_capacity_kw": key[0],
                    "pv_capacity_scenario": key[1], "consumption_scenario": key[2],
                    "previous_injection_kw": s.iloc[i-1], "current_injection_kw": s.iloc[i],
                    "injection_change_kw": ch, "ramp_rate_kw_per_hour": r,
                    "previous_status": prev_status, "current_status": curr_status,
                    "event_classification": ";".join(reasons),
                    "ramp_threshold_kw_per_hour": cfg["ramp_rate_threshold_kw_per_hour"],
                    "change_threshold_kw": cfg["sudden_change_threshold_kw"]
                })
        for typ, sign in [("MAX_EXPORT", "max"), ("MAX_IMPORT", "min"), ("MAX_ABSOLUTE_RAMP", "ramp")]:
            if typ == "MAX_EXPORT": idx = s.idxmax()
            elif typ == "MAX_IMPORT": idx = s.idxmin()
            else: idx = valid_ramp.abs().idxmax() if len(valid_ramp) else None
            if idx is not None:
                row = g.loc[idx]
                peak_rows.append({"pv_capacity_kw":key[0],"pv_capacity_scenario":key[1],
                    "consumption_scenario":key[2],"peak_type":typ,"timestamp_utc":row["timestamp"],
                    "net_injection_kw":row["net_grid_injection_kw"],
                    "ramp_rate_kw_per_hour":row["ramp_rate_kw_per_hour"]})
        for typ in ["EXPORT","IMPORT"]:
            n, st, en = _longest_run(g.assign(injection_status=status), typ)
            peak_rows.append({"pv_capacity_kw":key[0],"pv_capacity_scenario":key[1],
                "consumption_scenario":key[2],"peak_type":f"LONGEST_CONSECUTIVE_{typ}",
                "timestamp_utc":st,"period_end_utc":en,"duration_intervals":n})
    metrics = pd.DataFrame(metric_rows)
    ramps = pd.concat(ramp_parts, ignore_index=True)
    events = pd.DataFrame(event_rows, columns=[
        "timestamp_utc","pv_capacity_kw","pv_capacity_scenario","consumption_scenario",
        "previous_injection_kw","current_injection_kw","injection_change_kw",
        "ramp_rate_kw_per_hour","previous_status","current_status","event_classification",
        "ramp_threshold_kw_per_hour","change_threshold_kw"])
    peaks = pd.DataFrame(peak_rows)
    comparison = metrics[["pv_capacity_kw","pv_capacity_scenario","consumption_scenario",
        "std_net_injection_kw","injection_range_kw","max_absolute_ramp_rate_kw_per_hour",
        "export_interval_pct","import_interval_pct","export_import_status_transitions"]].copy()
    recs = recommendations(metrics, events, cfg)
    return metrics, ramps, events, peaks, comparison, recs

def recommendations(metrics, events, cfg):
    rows=[]
    def add(row, rid, category, metric, value, threshold, priority, reason, action, period="scenario summary"):
        rows.append({"recommendation_id":rid,"pv_capacity_kw":row["pv_capacity_kw"],
            "pv_capacity_scenario":row["pv_capacity_scenario"],"consumption_scenario":row["consumption_scenario"],
            "category":category,"triggering_metric":metric,"observed_value":value,
            "configured_threshold":threshold,"priority":priority,"reason":reason,
            "suggested_action":action,"evidence_period":period,
            "advisory_only":True})
    for _, r in metrics.iterrows():
        if r["max_absolute_ramp_rate_kw_per_hour"] >= cfg["ramp_rate_threshold_kw_per_hour"]:
            add(r,"REC-RAMP","Solar/injection ramp monitoring","max_absolute_ramp_rate_kw_per_hour",
                r["max_absolute_ramp_rate_kw_per_hour"],cfg["ramp_rate_threshold_kw_per_hour"],"HIGH",
                "Scenario maximum ramp meets/exceeds the configurable prototype threshold.",
                "Review higher-resolution synchronized PV and net-meter data; assess ramp patterns.")
        if r["export_interval_pct"] > 0:
            add(r,"REC-EXPORT","Export variability monitoring","export_interval_pct",
                r["export_interval_pct"],"> 0%","MEDIUM",
                "This scenario contains estimated positive net-injection intervals.",
                "Monitor export intervals with bidirectional meter data; verify against feeder telemetry.")
        if r["import_interval_pct"] > 0:
            add(r,"REC-LOAD","Demand alignment","import_interval_pct",
                r["import_interval_pct"],"> 0%","LOW",
                "This scenario contains estimated import intervals under illustrative load assumptions.",
                "Explore shifting flexible demand toward solar-available periods; validate with measured load.")
    if len(events):
        for _, e in events.iterrows():
            if "EXPORT_IMPORT_TRANSITION" in e["event_classification"]:
                rows.append({"recommendation_id":"REC-TRANSITION","pv_capacity_kw":e["pv_capacity_kw"],
                    "pv_capacity_scenario":e["pv_capacity_scenario"],"consumption_scenario":e["consumption_scenario"],
                    "category":"Transition monitoring","triggering_metric":"status_transition",
                    "observed_value":e["event_classification"],"configured_threshold":"sign change",
                    "priority":"MEDIUM","reason":"Estimated net injection changed directly between import and export.",
                    "suggested_action":"Review transition timing with synchronized generation, demand and meter observations.",
                    "evidence_period":str(e["timestamp_utc"]),"advisory_only":True})
    # One system-wide measurement recommendation: actual feeder conditions are not inferable here.
    rows.append({"recommendation_id":"REC-MEASURE","pv_capacity_kw":np.nan,
        "pv_capacity_scenario":"ALL","consumption_scenario":"ALL","category":"Measurement readiness",
        "triggering_metric":"availability_of_measured_feeder_data","observed_value":"not available",
        "configured_threshold":"measured telemetry required","priority":"HIGH",
        "reason":"Current injection values use hypothetical PV capacity scenarios and synthetic consumption profiles.",
        "suggested_action":"Collect synchronized inverter output, local load, bidirectional meter and feeder telemetry before making operational grid claims.",
        "evidence_period":"project-wide limitation","advisory_only":True})
    return pd.DataFrame(rows)
