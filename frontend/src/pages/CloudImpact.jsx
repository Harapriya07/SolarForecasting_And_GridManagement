import { useState } from "react";
import { CloudSun, Activity, Zap } from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
} from "recharts";
import { PageIntro, Panel, KPI, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

export default function CloudImpact() {
  const [feeder, setFeeder] = useState("FDR-01");
  const [cap, setCap] = useState("10");
  const [scenario, setScenario] = useState("HIGH");

  const p = {
    feeder_id: feeder,
    pv_capacity_kwp: Number(cap),
    consumption_scenario: scenario,
    limit: 500,
  };

  const attenuationParams = {
    feeder_id: feeder,
    limit: 500,
  };

  const {
    data: attenuation,
    loading: aL,
    error: aE,
    refresh: aR,
  } = useApi("/cloud/attenuation", attenuationParams);

  const {
    data: events,
    loading: eL,
    error: eE,
    refresh: eR,
  } = useApi("/cloud/events", p);

  const {
    data: impact,
    loading: iL,
    error: iE,
    refresh: iR,
  } = useApi("/cloud/impact", p);

  const attenuationRows = attenuation?.rows || [];
  const eventRows = events?.rows || [];
  const impactRows = impact?.rows || [];

  const chart = attenuationRows.map((r) => ({
    t: new Date(r.timestamp).toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
    }),
    attenuation: Number(r.event_attenuation_factor || 0),
  }));

  const reductions = impactRows.map((r, i) => ({
    name: r.event_id || `Event ${i + 1}`,
    reduction: Number(r.max_generation_reduction_kw || 0),
  }));

  const maxReduction = impactRows.length
    ? Math.max(...reductions.map((r) => r.reduction))
    : 0;

  return (
    <>
      <PageIntro
        eyebrow="CLOUD IMPACT"
        title="Synthetic cloud-transient impact"
        desc="Compare simulated cloud effects on feeder generation and injection. This is not measured cloud movement or telemetry."
      />

      <div className="filter-row">
        <Select
          label="Feeder"
          value={feeder}
          onChange={setFeeder}
          options={["FDR-01", "FDR-02", "FDR-03", "FDR-04", "FDR-05"].map(
            (x) => ({
              value: x,
              label: x,
            })
          )}
        />

        <Select
          label="PV capacity"
          value={cap}
          onChange={setCap}
          options={[1, 5, 10].map((x) => ({
            value: String(x),
            label: `${x} kWp`,
          }))}
        />

        <Select
          label="Consumption"
          value={scenario}
          onChange={setScenario}
          options={["LOW", "MEDIUM", "HIGH"].map((x) => ({
            value: x,
            label: x,
          }))}
        />
      </div>

      {aL || eL || iL ? (
        <div className="empty-note">
          Loading cloud simulation data...
        </div>
      ) : aE || eE || iE ? (
        <div className="empty-note">
          {aE || eE || iE}
          <button
            onClick={() => {
              aR();
              eR();
              iR();
            }}
          >
            Retry
          </button>
        </div>
      ) : (
        <>
          <div className="kpi-grid three">
            <KPI
              label="Cloud attenuation records"
              value={attenuationRows.length}
              unit="rows"
              meta="Phase 09 attenuation timeseries"
              icon={CloudSun}
            />

            <KPI
              label="Impact records"
              value={impactRows.length}
              unit="events"
              meta="Phase 09 impact summary"
              icon={Activity}
              tone="amber"
            />

            <KPI
              label="Maximum generation reduction"
              value={maxReduction.toFixed(2)}
              unit="kW"
              meta={`${feeder} · ${cap} kWp · ${scenario}`}
              icon={Zap}
              tone="blue"
            />
          </div>

          <div className="content-grid">
            <Panel
              title="Cloud attenuation"
              sub="Synthetic event attenuation factor over time"
            >
              {chart.length ? (
                <ResponsiveContainer width="100%" height={270}>
                  <LineChart data={chart}>
                    <CartesianGrid strokeDasharray="3 3" />

                    <XAxis dataKey="t" />

                    <YAxis
                      domain={[0, 1]}
                      tickFormatter={(value) => value.toFixed(2)}
                    />

                    <Tooltip
                      formatter={(value) => [
                        Number(value).toFixed(2),
                        "Attenuation factor",
                      ]}
                    />

                    <Line
                      type="monotone"
                      dataKey="attenuation"
                      name="Attenuation factor"
                      stroke="#8ab52d"
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="empty-note">
                  No attenuation records for this feeder.
                </div>
              )}
            </Panel>

            <Panel
              title="Generation reduction by event"
              sub="Maximum simulated generation reduction reported by Phase 09"
            >
              {reductions.length ? (
                <ResponsiveContainer width="100%" height={270}>
                  <BarChart data={reductions}>
                    <CartesianGrid strokeDasharray="3 3" />

                    <XAxis dataKey="name" />

                    <YAxis />

                    <Tooltip
                      formatter={(value) => [
                        `${Number(value).toFixed(2)} kW`,
                        "Generation reduction",
                      ]}
                    />

                    <Bar
                      dataKey="reduction"
                      name="Generation reduction (kW)"
                      fill="#e9a23b"
                    />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="empty-note">
                  No cloud impact records for this selection.
                </div>
              )}
            </Panel>
          </div>

          <Panel title="Methodology">
            <div className="empty-note">
              Phase 09: Synthetic five-minute cloud-transient simulation.
              Attenuation and generation-reduction values are simulated
              estimates, not measured cloud movement or feeder telemetry.
            </div>
          </Panel>
        </>
      )}
    </>
  );
}