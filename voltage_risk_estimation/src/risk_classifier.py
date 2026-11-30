from __future__ import annotations

def classify_pu(vpu: float, t):
    if vpu < t.critical_min_pu:
        return 'LOW_VOLTAGE_CRITICAL'
    if vpu < t.normal_min_pu:
        return 'LOW_VOLTAGE_WARNING'
    if vpu > t.critical_max_pu:
        return 'HIGH_VOLTAGE_CRITICAL'
    if vpu > t.normal_max_pu:
        return 'HIGH_VOLTAGE_WARNING'
    return 'NORMAL'
