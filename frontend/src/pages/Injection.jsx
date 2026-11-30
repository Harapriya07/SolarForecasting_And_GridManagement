import { useState } from "react";
import { Zap, ArrowDownRight, ArrowUpRight, Scale } from "lucide-react";
import { InjectionChart, MixChart } from "../components/Charts";
import { PageIntro, Panel, KPI, Select, Status } from "../components/UI";
import { useApi } from "../hooks/useApi";

const sorted = rows => [...(rows || [])].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
const formatTime = value => new Date(value).toLocaleString("en-IN", {
  timeZone: "Asia/Kolkata", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: false
});

export default function Injection() {
  const [load, setLoad] = useState("HIGH");
  const [cap, setCap] = useState("10");
  const { data, loading, error, refresh } = useApi("/forecasts/injection", {
    capacity_kw: Number(cap), consumption_scenario: load, limit: 500
  });
  const rows = sorted(data);
  const chart = rows.map(r => ({
    hour: new Date(r.timestamp).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false }),
    injection: Number(r.net_injection_kw),
    generation: Number(r.generation_kw),
    consumption: Number(r.local_consumption_kw)
  }));
  const exports = rows.filter(r => r.status === "EXPORT").length;
  const imports = rows.filter(r => r.status === "IMPORT").length;
  const balanced = rows.filter(r => r.status !== "EXPORT" && r.status !== "IMPORT").length;
  const netEnergy = rows.reduce((s, r) => s + Number(r.net_energy_kwh || 0), 0);

  return <>
    <PageIntro eyebrow="POWER FLOW ESTIMATION" title="Grid injection analysis"
      desc="Inspect database-backed net-injection estimates for selected PV capacity and synthetic consumption scenarios."/>
    <div className="filter-row">
      <Select label="PV capacity" value={cap} onChange={setCap} options={[{value:"1",label:"1 kWp"},{value:"5",label:"5 kWp"},{value:"10",label:"10 kWp"}]}/>
      <Select label="Consumption scenario" value={load} onChange={setLoad} options={["LOW","MEDIUM","HIGH"].map(x=>({value:x,label:x}))}/>
    </div>
    {loading ? <div className="empty-note">Loading injection forecasts...</div> :
      error ? <div className="empty-note">{error} <button onClick={refresh}>Retry</button></div> :
      <>
        <div className="kpi-grid">
          <KPI label="Net energy balance" value={netEnergy.toFixed(2)} unit="kWh" meta="Sum of stored net interval energy" icon={Zap}/>
          <KPI label="Export intervals" value={exports} unit="intervals" meta="Positive estimated net injection" icon={ArrowUpRight} tone="lime"/>
          <KPI label="Import intervals" value={imports} unit="intervals" meta="Negative estimated net injection" icon={ArrowDownRight} tone="red"/>
          <KPI label="Balanced intervals" value={balanced} unit="intervals" meta="Neither export nor import status" icon={Scale} tone="blue"/>
        </div>
        <Panel title="Net grid injection profile" sub="Positive values indicate estimated export; negative values indicate estimated import">
          {rows.length ? <InjectionChart data={chart}/> : <div className="empty-note">No injection records for this selection.</div>}
        </Panel>
        <Panel title="Generation vs local consumption" sub={`${cap} kWp · ${load} synthetic consumption scenario`}>
          {rows.length ? <MixChart data={chart}/> : <div className="empty-note">No records to chart.</div>}
        </Panel>
        <Panel title="Hourly injection records" sub="Backend records · power values in kW">
          <div className="table-wrap"><table><thead><tr><th>Timestamp (IST)</th><th>Generation</th><th>Local consumption</th><th>Net injection</th><th>Net energy</th><th>Status</th></tr></thead>
            <tbody>{rows.map(r => <tr key={r.id}>
              <td>{formatTime(r.timestamp)}</td><td>{Number(r.generation_kw).toFixed(3)} kW</td>
              <td>{Number(r.local_consumption_kw).toFixed(3)} kW</td><td>{Number(r.net_injection_kw).toFixed(3)} kW</td>
              <td>{Number(r.net_energy_kwh).toFixed(3)} kWh</td><td><Status value={r.status}/></td>
            </tr>)}</tbody>
          </table></div>
        </Panel>
      </>
    }
  </>;
}
