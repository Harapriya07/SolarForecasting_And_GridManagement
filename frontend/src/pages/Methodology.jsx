import { Database, CloudSun, Calculator, Activity, ShieldAlert } from "lucide-react";
import { PageIntro, Panel } from "../components/UI";
import { useApi } from "../hooks/useApi";

const blocks = [
  ["Weather inputs","Open-Meteo historical and forecast weather/irradiance inputs. NASA POWER is retained as a separate model-derived comparison source.","Open-Meteo · NASA POWER",CloudSun],
  ["PV generation estimation","Physics-informed PV baseline with configurable hypothetical installed-capacity scenarios and performance assumptions.","Phase 03",Calculator],
  ["Grid injection estimation","Estimated net injection is calculated as PV generation minus illustrative local consumption.","Phase 04",Activity],
  ["Variability analysis","Ramp rates, standard deviation, coefficient of variation, status transitions and threshold-based event detection.","Phase 05",Activity],
  ["Feeder aggregation","Feeder-level aggregation using hypothetical feeder zones and rooftop installation scenarios.","Phase 08",Database],["Cloud transients","Synthetic five-minute cloud-transient simulation.","Phase 09",CloudSun],["Voltage risk","Assumption-driven feeder voltage-risk screening engine.","Phase 10",ShieldAlert],["Grid actions","Assumption-driven grid-action simulation and decision-support prototype.","Phase 11",Activity],["Backend data layer","Read APIs backed by FastAPI, PostgreSQL, SQLAlchemy and Alembic migrations.","Phase 06",Database]
];

export default function Methodology() {
  const { data: health, loading, error, refresh } = useApi("/health");
  const { data: clusters } = useApi("/clusters");

  return <>
    <PageIntro eyebrow="TRANSPARENCY & PROVENANCE" title="Data & methodology"
      desc="Understand the data sources, calculations, assumptions and limitations behind SolarGrid."/>
    <Panel title="Backend connection" sub="Live health check from the Phase 06 API">
      {loading ? <div className="empty-note">Checking backend...</div> :
        error ? <div className="empty-note">API connection error: {error} <button onClick={refresh}>Retry</button></div> :
        <div className="metric-list">
          <div><span>API status</span><b>{health?.status}</b></div>
          <div><span>Database status</span><b>{health?.database}</b></div>
          <div><span>Registered clusters</span><b>{clusters?.length ?? "Loading"}</b></div>
        </div>
      }
    </Panel>

    <div className="method-grid">
      {blocks.map(([title,desc,tag,Icon]) => <div className="method-card card" key={title}>
        <div className="method-icon"><Icon/></div>
        <div className="eyebrow">{tag}</div><h3>{title}</h3><p>{desc}</p>
      </div>)}
    </div>

    <Panel title="Data interpretation" sub="Read these distinctions before interpreting the dashboard">
      <div className="interpret-list">
        <div><b>Model-derived weather</b><p>Weather and irradiance products are not local rooftop sensor measurements.</p></div>
        <div><b>Forecast estimate</b><p>PV generation is a physics-informed estimate using hypothetical capacity scenarios, not measured inverter output.</p></div>
        <div><b>Synthetic consumption</b><p>LOW, MEDIUM and HIGH load profiles are illustrative assumptions, not measured household demand.</p></div>
        <div><b>Estimated injection</b><p>Net injection is a scenario estimate, not actual bidirectional meter or feeder telemetry.</p></div>
      </div>
    </Panel>

    <Panel title="Known limitations">
      <ul className="limitation-list">
        <li>No verified rooftop PV inventory or actual generation labels.</li>
        <li>No synchronized household load, net-meter, battery or curtailment measurements.</li>
        <li>No feeder-level voltage, transformer loading or reverse power-flow telemetry.</li>
        <li>One representative weather query point must not be interpreted as five independent cluster observations.</li>
        <li>Phase 08–11 values are scenario outputs, not DISCOM telemetry, measured voltage, inverter telemetry or physical control.</li><li>Recommendations and grid actions are decision support only; the system does not control the grid.</li>
      </ul>
    </Panel>
  </>;
}