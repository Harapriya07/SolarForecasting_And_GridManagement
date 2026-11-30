import { useState } from "react";
import { Sun, Database, Calculator } from "lucide-react";
import { GenerationChart } from "../components/Charts";
import { PageIntro, Panel, KPI, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

const sorted = rows => [...(rows || [])].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
const formatTime = value => new Date(value).toLocaleString("en-IN", {
  timeZone: "Asia/Kolkata", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: false
});

export default function Forecast() {
  const [cap, setCap] = useState("10");
  const { data, loading, error, refresh } = useApi("/forecasts/generation", { capacity_kw: Number(cap), limit: 500 });
  const rows = sorted(data);
  const chart = rows.map(r => ({
    hour: new Date(r.timestamp).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false }),
    generation: Number(r.generation_kw)
  }));
  const peak = rows.length ? Math.max(...rows.map(r => Number(r.generation_kw))) : 0;
  const totalEnergy = rows.reduce((s, r) => s + Number(r.energy_kwh || 0), 0);
  const first = rows[0];

  return <>
    <PageIntro eyebrow="PREDICTIVE ANALYTICS" title="Solar generation forecast"
      desc="Hourly PV generation estimates retrieved from the Phase 06 database."/>
    <div className="filter-row">
      <Select label="PV capacity scenario" value={cap} onChange={setCap}
        options={[{value:"1",label:"1 kWp"},{value:"5",label:"5 kWp"},{value:"10",label:"10 kWp"}]}/>
      <span className="muted-small">{rows.length} records returned for this capacity</span>
    </div>
    {loading ? <div className="empty-note">Loading generation forecasts...</div> :
      error ? <div className="empty-note">{error} <button onClick={refresh}>Retry</button></div> :
      <>
        <div className="kpi-grid three">
          <KPI label="Peak estimated generation" value={peak.toFixed(2)} unit="kW" meta="Maximum in selected forecast records" icon={Sun}/>
          <KPI label="Estimated energy total" value={totalEnergy.toFixed(2)} unit="kWh" meta="Sum of stored interval energy estimates" icon={Calculator} tone="blue"/>
          <KPI label="Forecast records" value={rows.length} unit="rows" meta={first?.data_classification || "Database records"} icon={Database} tone="amber"/>
        </div>
        <Panel title="Generation profile" sub="Estimated PV output · kW">
          {rows.length ? <GenerationChart data={chart}/> : <div className="empty-note">No forecast records for this capacity.</div>}
        </Panel>
        <Panel title="Hourly forecast records" sub="Values returned by the backend">
          <div className="table-wrap"><table><thead><tr><th>Timestamp (IST)</th><th>Generation (kW)</th><th>Energy (kWh)</th><th>Method</th><th>Weather source</th><th>Data class</th></tr></thead>
            <tbody>{rows.map(r => <tr key={r.id}>
              <td>{formatTime(r.timestamp)}</td><td>{Number(r.generation_kw).toFixed(3)}</td>
              <td>{Number(r.energy_kwh).toFixed(3)}</td><td>{r.method}</td>
              <td>{r.weather_source}</td><td><span className="table-tag">{r.data_classification}</span></td>
            </tr>)}</tbody>
          </table></div>
        </Panel>
      </>
    }
  </>;
}