from __future__ import annotations
import math

RISK_MAP={"NORMAL":0.0,"LOW_VOLTAGE_WARNING":0.5,"HIGH_VOLTAGE_WARNING":0.5,"LOW_VOLTAGE_CRITICAL":1.0,"HIGH_VOLTAGE_CRITICAL":1.0}

def risk_from_pu(v, t):
    if v < t["critical_min_pu"]: return "LOW_VOLTAGE_CRITICAL"
    if v < t["normal_min_pu"]: return "LOW_VOLTAGE_WARNING"
    if v > t["critical_max_pu"]: return "HIGH_VOLTAGE_CRITICAL"
    if v > t["normal_max_pu"]: return "HIGH_VOLTAGE_WARNING"
    return "NORMAL"

def score_candidate(base_v, result_v, base_net, result_net, action, current_soc, next_soc, weights, thresholds):
    def norm_dev(v): return min(1.0, abs(float(v)-1.0)/0.10)
    def norm_export(p): return min(1.0, max(0.0,float(p))/max(1.0,abs(base_net)+1.0))
    def norm_import(p): return min(1.0, max(0.0,-float(p))/max(1.0,abs(base_net)+1.0))
    vals={
      "voltage_deviation": norm_dev(result_v),
      "voltage_risk": RISK_MAP[risk_from_pu(result_v,thresholds)],
      "excess_export": norm_export(result_net),
      "excess_import": norm_import(result_net),
      "pv_curtailment": min(1.0,max(0.0,float(action.parameters.get("curtailment_pct",0))/100.0)),
      "battery_throughput": min(1.0,abs(float(action.parameters.get("battery_power_kw",0)))/10.0),
      "battery_degradation": min(1.0,abs(float(action.parameters.get("battery_power_kw",0)))*0.02),
      "action_complexity": min(1.0,len(action.components)/2.0),
    }
    total=sum(float(weights[k])*vals[k] for k in vals)/sum(float(v) for v in weights.values())
    return total, vals
