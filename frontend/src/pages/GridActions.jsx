import { useState } from "react";
import {
  BatteryCharging,
  ShieldCheck,
  Zap,
  Activity,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { PageIntro, Panel, KPI, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

const fmt = (value, digits = 2) =>
  value === null || value === undefined || value === ""
    ? "—"
    : Number(value).toFixed(digits);

export default function GridActions() {
  const [feeder, setFeeder] = useState("FDR-01");
  const [cap, setCap] = useState("10");
  const [scenario, setScenario] = useState("HIGH");

  const p = {
    feeder_id: feeder,
    pv_capacity_kwp: Number(cap),
    consumption_scenario: scenario,
    limit: 500,
  };

  const {
    data: selectedData,
    loading: selectedLoading,
    error: selectedError,
  } = useApi("/grid-actions/selected", p);

  const {
    data: batteryData,
    loading: batteryLoading,
  } = useApi("/grid-actions/battery", p);

  const {
    data: violationData,
    loading: violationLoading,
  } = useApi("/grid-actions/candidates/violations", p);

  const selected = selectedData?.rows || [];
  const battery = batteryData?.rows || [];
  const violations = violationData?.rows || [];

  /*
   * Build the action distribution directly from the selected
   * decision-point records instead of relying on a backend
   * aggregate count field.
   */
  const actionCounts = {};

  selected.forEach((row) => {
    const action =
      row.selected_action ||
      row.action_type ||
      row.action ||
      "UNKNOWN";

    actionCounts[action] = (actionCounts[action] || 0) + 1;
  });

  const dist = Object.entries(actionCounts)
    .map(([action, count]) => ({
      action,
      count,
    }))
    .sort((a, b) => b.count - a.count);

  const latest = selected[selected.length - 1] || {};

  const loading =
    selectedLoading || batteryLoading || violationLoading;

  const error =
    selectedError;

  return (
    <>
      <PageIntro
        eyebrow="GRID-ACTION DECISION SUPPORT"
        title="Offline action simulation"
        desc="Review the best-scoring feasible candidate among configured simulated actions."
      />

      <div className="empty-note">
        <ShieldCheck size={16} />
        Offline scenario-based decision support. No physical inverter,
        battery, or utility control is performed.
      </div>

      <div className="filter-row">
        <Select
          label="Feeder"
          value={feeder}
          onChange={setFeeder}
          options={[
            "FDR-01",
            "FDR-02",
            "FDR-03",
            "FDR-04",
            "FDR-05",
          ].map((x) => ({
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

      {loading ? (
        <div className="empty-note">
          Loading decision-support data...
        </div>
      ) : error ? (
        <div className="empty-note">
          {error}
        </div>
      ) : (
        <>
          <div className="kpi-grid">
            <KPI
              label="Selected decisions"
              value={selected.length}
              unit="rows"
              meta="Filtered decision points"
              icon={Activity}
            />

            <KPI
              label="Battery records"
              value={battery.length}
              unit="rows"
              meta="Sequential simulated SOC"
              icon={BatteryCharging}
              tone="blue"
            />

            <KPI
              label="Recorded violations"
              value={violations.length}
              unit="rows"
              meta="Rejected/infeasible candidates"
              icon={ShieldCheck}
              tone="red"
            />

            <KPI
              label="Latest action"
              value={
                latest.selected_action ||
                latest.action_type ||
                latest.action ||
                "—"
              }
              unit=""
              meta="Last returned decision point"
              icon={Zap}
              tone="amber"
            />
          </div>

          <div className="content-grid">
            <Panel title="Selected action distribution">
              {dist.length > 0 ? (
                <ResponsiveContainer width="100%" height={270}>
                  <BarChart data={dist}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis
                      dataKey="action"
                      tick={{ fontSize: 11 }}
                      interval={0}
                    />
                    <YAxis
                      allowDecimals={false}
                      label={{
                        value: "Decision points",
                        angle: -90,
                        position: "insideLeft",
                      }}
                    />
                    <Tooltip />
                    <Bar
                      dataKey="count"
                      name="Selected decisions"
                      fill="#8ab52d"
                    />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="empty-note">
                  No selected action records are available for the
                  current filter.
                </div>
              )}
            </Panel>

            <Panel title="Decision explanation">
              <div className="metric-list">
                <div>
                  <span>Operating condition</span>
                  <b>
                    {latest.condition ||
                      latest.operating_condition ||
                      "—"}
                  </b>
                </div>

                <div>
                  <span>Before net injection</span>
                  <b>
                    {latest.before_net_injection_kw !== null &&
                    latest.before_net_injection_kw !== undefined
                      ? `${fmt(
                          latest.before_net_injection_kw
                        )} kW`
                      : "—"}
                  </b>
                </div>

                <div>
                  <span>After net injection</span>
                  <b>
                    {latest.after_net_injection_kw !== null &&
                    latest.after_net_injection_kw !== undefined
                      ? `${fmt(
                          latest.after_net_injection_kw
                        )} kW`
                      : "—"}
                  </b>
                </div>

                <div>
                  <span>Objective score</span>
                  <b>
                    {latest.objective_score !== null &&
                    latest.objective_score !== undefined
                      ? fmt(latest.objective_score, 4)
                      : "—"}
                  </b>
                </div>

                <div>
                  <span>Feeder</span>
                  <b>{latest.feeder_id || feeder}</b>
                </div>

                <div>
                  <span>PV scenario</span>
                  <b>
                    {latest.pv_capacity_kwp ??
                      latest.pv_scenario_kwp ??
                      Number(cap)}{" "}
                    kWp
                  </b>
                </div>

                <div>
                  <span>Consumption scenario</span>
                  <b>
                    {latest.consumption_scenario || scenario}
                  </b>
                </div>
              </div>
            </Panel>
          </div>

          <Panel title="Decision-support interpretation">
            <div className="empty-note">
              Phase 11: Assumption-driven grid-action simulation and
              decision-support prototype. The selected action is the
              best-scoring feasible candidate within the configured
              simulation; it is not a physical control command.
            </div>
          </Panel>
        </>
      )}
    </>
  );
}