import { useEffect, useState } from "react";
import { Activity, Zap, Sun, TrendingUp } from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { PageIntro, Panel, KPI, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

const fmt = (v) => Number(v || 0).toFixed(2);

export default function FeederDashboard() {
  const [feeder, setFeeder] = useState("FDR-01");
  const [cap, setCap] = useState("10");
  const [scenario, setScenario] = useState("HIGH");

  const params = {
    feeder_id: feeder,
    pv_capacity_kwp: Number(cap),
    consumption_scenario: scenario,
    limit: 500,
  };

  const {
    data: g,
    loading: gl,
    error: ge,
    refresh: gr,
  } = useApi("/feeders/generation", params);

  const {
    data: i,
    loading: il,
    error: ie,
    refresh: ir,
  } = useApi("/feeders/injection", params);

  const {
    data: v,
    loading: vl,
    error: ve,
    refresh: vr,
  } = useApi("/feeders/variability", params);

  const { data: fs } = useApi("/feeders");

  const gen = g?.rows || [];
  const inj = i?.rows || [];
  const metric = (v?.rows || [])[0];

  // Phase 08 injection output uses net_injection_kwh.
  const chart = inj.map((r) => ({
    t: new Date(r.timestamp).toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
    }),
    injection: Number(r.net_injection_kwh || 0),
  }));

  // Phase 08 generation output uses generation_kwh.
  const peak = gen.length
    ? Math.max(...gen.map((r) => Number(r.generation_kwh || 0)))
    : 0;

  // Phase 08 variability output uses absolute_ramp_rate_kwh_per_hour.
  const maxRamp = Number(
  metric?.maximum_absolute_ramp_rate_kwh_per_hour || 0
  );

  const meanInjection = inj.length
    ? inj.reduce(
        (sum, r) => sum + Number(r.net_injection_kwh || 0),
        0
      ) / inj.length
    : 0;

  return (
    <>
      <PageIntro
        eyebrow="FEEDER-LEVEL DASHBOARD"
        title="Hypothetical feeder operating view"
        desc="Phase 08 feeder aggregation with scenario filters and bounded API responses."
      />

      <div className="filter-row">
        <Select
          label="Feeder"
          value={feeder}
          onChange={setFeeder}
          options={(
            fs?.feeders || [
              "FDR-01",
              "FDR-02",
              "FDR-03",
              "FDR-04",
              "FDR-05",
            ]
          ).map((x) => ({
            value: x,
            label: x,
          }))}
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

      {(gl || il || vl) ? (
        <div className="empty-note">Loading feeder data...</div>
      ) : ge || ie || ve ? (
        <div className="empty-note">
          {ge || ie || ve}
          <button
            onClick={() => {
              gr();
              ir();
              vr();
            }}
          >
            Retry
          </button>
        </div>
      ) : (
        <>
          <div className="kpi-grid">
            <KPI
              label="Peak generation"
              value={fmt(peak)}
              unit="kWh"
              meta={`${feeder} · ${cap} kWp`}
              icon={Sun}
            />

            <KPI
              label="Mean net injection"
              value={fmt(meanInjection)}
              unit="kWh"
              meta={`${scenario} consumption`}
              icon={Zap}
              tone="blue"
            />

            <KPI
              label="Maximum absolute ramp"
              value={fmt(maxRamp)}
              unit="kWh/h"
              meta="Phase 08 metric"
              icon={TrendingUp}
              tone="amber"
            />

            <KPI
              label="Records"
              value={inj.length}
              unit="rows"
              meta="Bounded API response"
              icon={Activity}
              tone="lime"
            />
          </div>

          <Panel
            title="Net injection profile"
            sub="Positive = estimated export · negative = estimated import"
          >
            {chart.length ? (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />

                  <XAxis dataKey="t" />

                  <YAxis />

                  <Tooltip
                    formatter={(value) => [
                      `${Number(value).toFixed(2)} kWh`,
                      "Net injection",
                    ]}
                  />

                  <Line
                    type="monotone"
                    dataKey="injection"
                    name="Net injection (kWh)"
                    stroke="#4388f5"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty-note">
                No records for this selection.
              </div>
            )}
          </Panel>

          <Panel title="Feeder interpretation">
            <div className="empty-note">
              Phase 08: Feeder-level aggregation using hypothetical feeder
              zones and rooftop installation scenarios. Values are simulated
              estimates, not measured feeder telemetry.
            </div>
          </Panel>
        </>
      )}
    </>
  );
}