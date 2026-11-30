from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Segment:
    feeder_id: str; from_bus: str; to_bus: str; length_km: float; r_ohm_per_km: float; x_ohm_per_km: float
    @property
    def r_ohm(self): return self.length_km*self.r_ohm_per_km
    @property
    def x_ohm(self): return self.length_km*self.x_ohm_per_km

@dataclass(frozen=True)
class FeederNetwork:
    feeder_id: str; nominal_voltage_v: float; source_voltage_pu: float; source_r_ohm: float; source_x_ohm: float; segments: tuple[Segment,...]; allocation: dict

def load_network(raw: dict) -> dict[str, FeederNetwork]:
    model=raw['model']; vll=float(model['nominal_voltage_kv_ll'])*1000
    if vll <= 0 or int(model.get('phases',3)) != 3: raise ValueError('Network must use a positive three-phase nominal voltage.')
    out={}
    for fid,cfg in raw['feeders'].items():
        segs=[]; buses=[]
        for s in cfg['segments']:
            vals=(float(s['length_km']),float(s['r_ohm_per_km']),float(s['x_ohm_per_km']))
            if any(v <= 0 for v in vals): raise ValueError(f'Invalid segment parameters for {fid}.')
            seg=Segment(str(fid),str(s['from_bus']),str(s['to_bus']),*vals); segs.append(seg); buses.append(seg.to_bus)
        if not segs or len({s.to_bus for s in segs}) != len(segs): raise ValueError(f'Radial topology invalid for {fid}.')
        if segs[0].from_bus != 'SRC' or any(segs[i].from_bus != segs[i-1].to_bus for i in range(1,len(segs))): raise ValueError(f'Segments for {fid} are not a single radial chain.')
        alloc=cfg['bus_allocation']
        if set(alloc) != set(buses): raise ValueError(f'Bus allocation mismatch for {fid}.')
        if abs(sum(float(v['load_fraction']) for v in alloc.values())-1)>1e-9 or abs(sum(float(v['pv_fraction']) for v in alloc.values())-1)>1e-9: raise ValueError(f'Allocation fractions must sum to 1 for {fid}.')
        for b,v in alloc.items():
            if float(v['load_fraction']) < 0 or float(v['pv_fraction']) < 0: raise ValueError(f'Negative allocation for {fid}/{b}.')
        out[fid]=FeederNetwork(fid,vll,float(model['source_voltage_pu']),float(model['source_impedance_ohm']['r']),float(model['source_impedance_ohm']['x']),tuple(segs),alloc)
    return out

def registry(networks: dict[str,FeederNetwork]):
    rows=[]
    for f,n in networks.items():
        for i,s in enumerate(n.segments,1):
            rows.append({'feeder_id':f,'segment_index':i,'from_bus':s.from_bus,'to_bus':s.to_bus,'length_km':s.length_km,'r_ohm_per_km':s.r_ohm_per_km,'x_ohm_per_km':s.x_ohm_per_km,'segment_r_ohm':s.r_ohm,'segment_x_ohm':s.x_ohm,'nominal_voltage_v_ll':n.nominal_voltage_v,'source_voltage_pu':n.source_voltage_pu})
    return rows
