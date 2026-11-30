
import { useState } from "react";
import { ShieldAlert, Activity, Zap } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from "recharts";
import { PageIntro, Panel, KPI, Select, Status } from "../components/UI";
import { useApi } from "../hooks/useApi";
export default function VoltageRisk(){
 const [feeder,setFeeder]=useState("FDR-01"),[cap,setCap]=useState("10"),[scenario,setScenario]=useState("HIGH");
 const p={feeder_id:feeder,pv_capacity_kwp:Number(cap),consumption_scenario:scenario,limit:500};
 const {data:s,loading:sl,error:se}=useApi("/voltage/summary",p); const {data:t,loading:tl,error:te}=useApi("/voltage/timeseries",p);
 const metrics=s?.data?.metrics||[], rows=t?.rows||[];
 const m=metrics[0]||{}; const chart=rows.map(r=>({t:new Date(r.timestamp).toLocaleTimeString("en-IN",{hour:"2-digit",minute:"2-digit"}),v:Number(r.voltage_pu||0)}));
 return <>
 <PageIntro eyebrow="VOLTAGE-RISK SCREENING" title="Estimated feeder voltage risk" desc="Assumption-driven screening using the Phase 10 electrical model."/>
 <div className="empty-note"><ShieldAlert size={16}/> Assumption-driven feeder voltage-risk screening — simulated estimates, not measured voltage.</div>
 <div className="filter-row"><Select label="Feeder" value={feeder} onChange={setFeeder} options={["FDR-01","FDR-02","FDR-03","FDR-04","FDR-05"].map(x=>({value:x,label:x}))}/><Select label="PV capacity" value={cap} onChange={setCap} options={[1,5,10].map(x=>({value:String(x),label:`${x} kWp`}))}/><Select label="Consumption" value={scenario} onChange={setScenario} options={["LOW","MEDIUM","HIGH"].map(x=>({value:x,label:x}))}/></div>
 {(sl||tl)?<div className="empty-note">Loading voltage-risk data...</div>:(se||te)?<div className="empty-note">{se||te}</div>:<>
 <div className="kpi-grid three"><KPI label="Minimum estimated voltage" value={Number(m.minimum_voltage_pu||m.min_voltage_pu||0).toFixed(4)} unit="pu" meta="Configured screening model" icon={ShieldAlert} tone="amber"/><KPI label="Maximum estimated voltage" value={Number(m.maximum_voltage_pu||m.max_voltage_pu||0).toFixed(4)} unit="pu" meta="Configured screening model" icon={Activity} tone="blue"/><KPI label="Timeseries records" value={rows.length} unit="rows" meta="Bounded API response" icon={Zap}/></div>
 <Panel title="Estimated voltage over time" sub="Per-unit voltage · simulated"><ResponsiveContainer width="100%" height={280}><LineChart data={chart}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="t"/><YAxis domain={["auto","auto"]}/><Tooltip/><Line dataKey="v" name="Voltage (pu)" stroke="#4388f5" dot={false}/></LineChart></ResponsiveContainer></Panel>
 <Panel title="Risk interpretation"><div className="empty-note">Thresholds are illustrative engineering screening thresholds, not statutory compliance limits.</div></Panel>
 </>}
 </>;
}
