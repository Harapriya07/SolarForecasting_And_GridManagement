from __future__ import annotations
import math

def reactive_from_pf(p_kw: float, pf: float) -> float:
    if not (0 < pf <= 1): raise ValueError('Power factor must be >0 and <=1.')
    return p_kw*math.tan(math.acos(pf))

def segment_voltage_drop_v(r_ohm: float, x_ohm: float, p_kw: float, q_kvar: float, v_ll: float) -> float:
    if v_ll <= 0: raise ValueError('Nominal line-to-line voltage must be positive.')
    return (r_ohm*p_kw*1000 + x_ohm*q_kvar*1000)/v_ll

def propagate_feeder(network, load_kw, pv_kw, load_pf, pv_pf, pv_q_support_pu=0.0, source_voltage_pu=None):
    source_pu=network.source_voltage_pu if source_voltage_pu is None else source_voltage_pu
    buses={}; v=network.nominal_voltage_v*source_pu
    # Each bus receives a local load and PV fraction. Positive P means consumption; PV is negative P.
    local={b:{'p_kw':load_kw*a['load_fraction']-pv_kw*a['pv_fraction'],'q_kvar':reactive_from_pf(load_kw*a['load_fraction'],load_pf)-reactive_from_pf(pv_kw*a['pv_fraction'],pv_pf)*pv_q_support_pu} for b,a in network.allocation.items()}
    downstream={b:{'p_kw':local[b]['p_kw'],'q_kvar':local[b]['q_kvar']} for b in local}
    for b in reversed([s.to_bus for s in network.segments]):
        parent=next((s.from_bus for s in network.segments if s.to_bus==b),None)
        if parent and parent != 'SRC':
            downstream[parent]['p_kw'] += downstream[b]['p_kw']; downstream[parent]['q_kvar'] += downstream[b]['q_kvar']
    total_p=downstream[network.segments[0].to_bus]['p_kw'] if network.segments else 0.0
    total_q=downstream[network.segments[0].to_bus]['q_kvar'] if network.segments else 0.0
    if network.source_r_ohm or network.source_x_ohm:
        v -= segment_voltage_drop_v(network.source_r_ohm, network.source_x_ohm, total_p, total_q, network.nominal_voltage_v)
    for s in network.segments:
        dp=downstream[s.to_bus]['p_kw']; dq=downstream[s.to_bus]['q_kvar']
        dv=segment_voltage_drop_v(s.r_ohm,s.x_ohm,dp,dq,network.nominal_voltage_v)
        v=v-dv
        buses[s.to_bus]={'voltage_v':v,'voltage_pu':v/network.nominal_voltage_v,'p_downstream_kw':dp,'q_downstream_kvar':dq,'voltage_drop_v':dv}
    return buses
