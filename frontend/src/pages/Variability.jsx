import { useState } from "react";
import { Activity, AlertTriangle, TrendingUp, Repeat } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { PageIntro, Panel, KPI, Status, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

const formatTime = value => new Date(value).toLocaleString("en-IN", {
  timeZone: "Asia/Kolkata", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: false
});

export default function Variability() {
  const [cap, setCap] = useState("10");
  const [scenario, setScenario] = useState("HIGH");

  const { data: metrics, loading: metricsLoading, error: metricsError, refresh: refreshMetrics } =
    useApi("/variability/metrics", { capacity_kw: Number(cap), consumption_scenario: scenario, limit: 500 });

  // The current events endpoint does not accept capacity/scenario filters.
  // Filter its returned records in the browser.
  const { data: allEvents, loading: eventsLoading, error: eventsError, refresh: refreshEvents } =
    useApi("/variability/events", { limit: 500 });

  const metric = (metrics || []).find(m =>
    Number(m.pv_capacity_kw) === Number(cap) &&
    m.consumption_scenario === scenario
  ) || (metrics || [])[0];

  const events = (allEvents || [])
    .filter(e => Number(e.pv_capacity_kw) === Number(cap) && e.consumption_scenario === scenario)
    .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));

  const chart = events.map(e => ({
    hour: new Date(e.timestamp).toLocaleTimeString("en-IN", {
      timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false
    }),
    ramp: Math.abs(Number(e.ramp_rate_kw_per_hour || 0))
  }));

  const loading = metricsLoading || eventsLoading;
  const error = metricsError || eventsError;
  const retry = () => { refreshMetrics(); refreshEvents(); };

  return <>
    <PageIntro eyebrow="FLUCTUATION INTELLIGENCE" title="Variability analysis"
      desc="Inspect stored variability metrics and detected injection events for the selected scenario."/>
    <div className="filter-row">
      <Select label="PV capacity" value={cap} onChange={setCap}
        options={[{value:"1",label:"1 kWp"},{value:"5",label:"5 kWp"},{value:"10",label:"10 kWp"}]}/>
      <Select label="Consumption scenario" value={scenario} onChange={setScenario}
        options={["LOW","MEDIUM","HIGH"].map(x=>({value:x,label:x}))}/>
    </div>

    {loading ? <div className="empty-note">Loading variability analysis...</div> :
      error ? <div className="empty-note">{error} <button onClick={retry}>Retry</button></div> :
      <>
        <div className="kpi-grid">
          <KPI label="Maximum absolute ramp" value={Number(metric?.max_absolute_ramp_rate_kw_per_hour || 0).toFixed(3)} unit="kW/h" meta="Selected capacity and load scenario" icon={TrendingUp} tone="amber"/>
          <KPI label="Injection standard deviation" value={Number(metric?.std_net_injection_kw || 0).toFixed(3)} unit="kW" meta="Selected scenario metric" icon={Activity}/>
          <KPI label="Event records" value={events.length} unit="events" meta="Filtered from stored event records" icon={AlertTriangle} tone="red"/>
          <KPI label="Export intervals" value={Number(metric?.export_interval_pct || 0).toFixed(1)} unit="%" meta={`Import intervals: ${Number(metric?.import_interval_pct || 0).toFixed(1)}%`} icon={Repeat} tone="blue"/>
        </div>

        <div className="content-grid">
          <Panel title="Detected event ramp rates" sub="Absolute ramp rate from matching event records · kW/h">
            {chart.length ? <ResponsiveContainer width="100%" height={260}>
              <LineChart data={chart}>
                <CartesianGrid strokeDasharray="3 3" vertical={false}/>
                <XAxis dataKey="hour" interval="preserveStartEnd"/>
                <YAxis/><Tooltip/>
                <Line dataKey="ramp" name="Absolute ramp (kW/h)" stroke="#e9a23b" strokeWidth={2.5} dot={false}/>
              </LineChart>
            </ResponsiveContainer> : <div className="empty-note">No matching event records for this scenario.</div>}
          </Panel>
          <Panel title="Scenario variability metrics" sub="Values returned by Phase 06">
            <div className="metric-list">
              <div><span>Observations</span><b>{metric?.observations ?? "—"}</b></div>
              <div><span>Mean net injection</span><b>{metric ? `${Number(metric.mean_net_injection_kw).toFixed(3)} kW` : "—"}</b></div>
              <div><span>Maximum net injection</span><b>{metric ? `${Number(metric.max_net_injection_kw).toFixed(3)} kW` : "—"}</b></div>
              <div><span>Minimum net injection</span><b>{metric ? `${Number(metric.min_net_injection_kw).toFixed(3)} kW` : "—"}</b></div>
              <div><span>Maximum absolute ramp</span><b>{metric ? `${Number(metric.max_absolute_ramp_rate_kw_per_hour).toFixed(3)} kW/h` : "—"}</b></div>
            </div>
          </Panel>
        </div>

        <Panel title="Detected fluctuation events" sub="Stored event records matching the selected capacity and consumption scenario">
          <div className="table-wrap"><table><thead><tr><th>Timestamp (IST)</th><th>Classification</th><th>Injection change</th><th>Ramp rate</th><th>Previous status</th><th>Current status</th></tr></thead>
            <tbody>{events.map(e => <tr key={e.id}>
              <td>{formatTime(e.timestamp)}</td><td>{e.classification}</td>
              <td>{Number(e.injection_change_kw).toFixed(3)} kW</td>
              <td>{Number(e.ramp_rate_kw_per_hour).toFixed(3)} kW/h</td>
              <td><Status value={e.previous_status}/></td><td><Status value={e.current_status}/></td>
            </tr>)}</tbody>
          </table></div>
        </Panel>
      </>
    }
  </>;
}
