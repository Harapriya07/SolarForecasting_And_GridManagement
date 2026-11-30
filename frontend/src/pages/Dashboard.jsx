import { useState } from "react";
import { Sun, Activity, Zap, AlertTriangle, ArrowUpRight, CalendarDays, MapPin, ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { GenerationChart, InjectionChart, MixChart } from "../components/Charts";
import { KPI, Panel, PageIntro, Status } from "../components/UI";
import { useApi } from "../hooks/useApi";

const sortRows = rows => [...(rows || [])].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
const hourLabel = value => new Date(value).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false });
const avg = rows => rows.length ? rows.reduce((s, r) => s + Number(r.net_injection_kw || 0), 0) / rows.length : 0;

export default function Dashboard() {
  const [capacity, setCapacity] = useState("10");
  const params = { capacity_kw: Number(capacity), limit: 500 };
  const { data: summary, loading: summaryLoading, error: summaryError, refresh: refreshSummary } = useApi("/dashboard/summary");
  const { data: clusters, loading: clustersLoading, error: clustersError, refresh: refreshClusters } = useApi("/clusters");
  const { data: generation, loading: genLoading, error: genError, refresh: refreshGen } = useApi("/forecasts/generation", params);
  const { data: injection, loading: injLoading, error: injError, refresh: refreshInj } = useApi("/forecasts/injection", { ...params, consumption_scenario: "HIGH" });
  const { data: recommendations, loading: recLoading, error: recError, refresh: refreshRec } = useApi("/recommendations", { consumption_scenario: "HIGH", limit: 5 });
  const { data: feeders } = useApi("/feeders");
  const { data: voltage } = useApi("/voltage/summary", { pv_capacity_kwp: Number(capacity), consumption_scenario: "HIGH" });
  const { data: actions } = useApi("/grid-actions/summary", { pv_capacity_kwp: Number(capacity), consumption_scenario: "HIGH" });
  const { data: cloud } = useApi("/cloud/summary", { pv_capacity_kwp: Number(capacity), consumption_scenario: "HIGH" });

  const genRows = sortRows(generation);
  const injRows = sortRows(injection);
  const chartGeneration = genRows.map(r => ({ hour: hourLabel(r.timestamp), generation: Number(r.generation_kw) }));
  const chartInjection = injRows.map(r => ({
    hour: hourLabel(r.timestamp),
    injection: Number(r.net_injection_kw),
    generation: Number(r.generation_kw),
    consumption: Number(r.local_consumption_kw)
  }));
  const peak = genRows.length ? Math.max(...genRows.map(r => Number(r.generation_kw))) : 0;
  const meanInjection = avg(injRows);
  const maxRamp = injRows.length > 1 ? Math.max(...injRows.slice(1).map((r, i) =>
    Math.abs(Number(r.net_injection_kw) - Number(injRows[i].net_injection_kw))
  )) : 0;
  const loading = summaryLoading || clustersLoading || genLoading || injLoading || recLoading;
  const error = summaryError || clustersError || genError || injError || recError;
  const retry = () => [refreshSummary, refreshClusters, refreshGen, refreshInj, refreshRec].forEach(fn => fn());

  return <>
    <PageIntro eyebrow="SYSTEM OVERVIEW" title="Bhubaneswar solar intelligence"
      desc="A consolidated view of rooftop generation estimates, scenario-based grid injection and variability signals."
      actions={<span className="date-chip"><CalendarDays size={15}/> Forecast records from backend</span>} />
    <div className="empty-note">Scenario-based integration: weather-derived PV estimates → feeder aggregation → synthetic cloud transients → assumption-driven voltage-risk screening → simulated grid-action decision support.</div>
    <div className="filter-row">
      <label className="filter"><span>PV capacity scenario</span>
        <select value={capacity} onChange={e => setCapacity(e.target.value)}>
          <option value="1">1 kWp</option><option value="5">5 kWp</option><option value="10">10 kWp</option>
        </select>
      </label>
      <span className="muted-small">Reference cluster · bhubaneswar_reference · HIGH consumption scenario</span>
    </div>

    {loading ? <div className="empty-note">Loading dashboard data from the backend...</div> :
      error ? <div className="empty-note">{error} <button onClick={retry}>Retry</button></div> :
      <>
        <div className="kpi-grid">
          <KPI label="Peak estimated generation" value={peak.toFixed(2)} unit="kW" meta={`${capacity} kWp scenario · selected forecast`} icon={Sun}/>
          <KPI label="Average net injection" value={meanInjection.toFixed(2)} unit="kW" meta="Selected capacity · HIGH consumption scenario? No — selected capacity · HIGH load" icon={Zap} tone="blue"/>
          <KPI label="Maximum hourly change" value={maxRamp.toFixed(2)} unit="kW" meta="Largest adjacent-record injection change" icon={Activity} tone="amber"/>
          <KPI label="Variability event records" value={summary?.record_counts?.variability_events ?? "—"} unit="events" meta="Stored Phase 05 event records" icon={AlertTriangle} tone="red"/>
          <KPI label="Hypothetical feeders" value={(feeders?.feeders || []).length || "—"} unit="feeders" meta="Phase 08 simulation zones" icon={MapPin} tone="lime"/>
          <KPI label="Voltage-risk groups" value={(voltage?.data?.metrics || []).length || "—"} unit="groups" meta="Phase 10 screening results" icon={Activity} tone="amber"/>
          <KPI label="Selected grid actions" value={(actions?.data?.selected_actions || []).reduce((n,r)=>n+Number(r.count||r.observations||0),0) || "—"} unit="decisions" meta="Phase 11 simulated decisions" icon={Zap} tone="blue"/>
        </div>
        <div className="content-grid main-charts">
          <Panel title="Solar generation forecast" sub="Backend generation estimates · kW"
            action={<Link className="text-link" to="/forecast">Explore forecast <ChevronRight size={14}/></Link>}>
            <GenerationChart data={chartGeneration}/>
          </Panel>
          <Panel title="Estimated net grid injection" sub="Positive = potential export · negative = import"
            action={<Link className="text-link" to="/injection">View analysis <ChevronRight size={14}/></Link>}>
            <InjectionChart data={chartInjection}/>
          </Panel>
        </div>
        <div className="content-grid lower-grid">
          <Panel title="Generation vs local consumption" sub="Selected capacity · HIGH synthetic load">
            <MixChart data={chartInjection}/>
          </Panel>
          <Panel title="Grid management recommendations" sub="Backend recommendation records"
            action={<Link className="text-link" to="/recommendations">All recommendations <ChevronRight size={14}/></Link>}>
            <div className="recommend-list">
              {(recommendations || []).map((r, i) => <div className="recommend-row" key={r.id ?? i}>
                <Status value={r.priority}/>
                <div><b>{r.category}</b><p>{r.suggested_action || r.reason}</p></div>
                <ArrowUpRight size={16}/>
              </div>)}
            </div>
          </Panel>
        </div>
        <Panel title="Backend cluster registry" sub="Actual cluster records returned by Phase 06">
          <div className="cluster-strip">
            {(clusters || []).map(c => <div className="cluster-chip" key={c.id}>
              <MapPin size={15}/><span>{c.name}</span><small>{c.code}</small>
            </div>)}
          </div>
        </Panel>
      </>
    }
  </>;
}