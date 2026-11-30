import { useState } from "react";
import { Target, Clock3, Lightbulb } from "lucide-react";
import { PageIntro, Panel, Status, Select } from "../components/UI";
import { useApi } from "../hooks/useApi";

export default function Recommendations() {
  const [scenario, setScenario] = useState("HIGH");
  const [priority, setPriority] = useState("ALL");

  const params = { consumption_scenario: scenario, limit: 500 };
  if (priority !== "ALL") params.priority = priority;

  const { data, loading, error, refresh } = useApi("/recommendations", params);
  const rows = data || [];
  const count = level => rows.filter(r => r.priority === level).length;

  return <>
    <PageIntro eyebrow="DECISION SUPPORT" title="Grid management recommendations"
      desc="Review scenario-triggered advisory recommendations stored by the backend."/>
    <div className="filter-row">
      <Select label="Consumption scenario" value={scenario} onChange={setScenario}
        options={["LOW","MEDIUM","HIGH"].map(x=>({value:x,label:x}))}/>
      <Select label="Priority" value={priority} onChange={setPriority}
        options={[{value:"ALL",label:"All priorities"},{value:"HIGH",label:"High"},{value:"MEDIUM",label:"Medium"},{value:"LOW",label:"Low"}]}/>
    </div>

    {loading ? <div className="empty-note">Loading recommendations...</div> :
      error ? <div className="empty-note">{error} <button onClick={refresh}>Retry</button></div> :
      <>
        <div className="recommend-summary">
          <div><span>Records returned</span><b>{rows.length}</b></div>
          <div><span>High priority</span><b>{count("HIGH")}</b></div>
          <div><span>Medium priority</span><b>{count("MEDIUM")}</b></div>
          <div><span>Low priority</span><b>{count("LOW")}</b></div>
        </div>
        <div className="recommend-cards">
          {rows.map((r, i) => <Panel key={r.id ?? i}
            title={r.category || `Recommendation ${i + 1}`}
            sub={r.recommendation_code || `Record ${i + 1}`}>
            <div className="rec-detail">
              <Status value={r.priority}/>
              <p>{r.reason}</p>
              <div className="rec-meta">
                <span><Target size={14}/> {r.triggering_metric}: {r.observed_value}</span>
                <span><Clock3 size={14}/> Evidence: {r.evidence_period || "Not specified"}</span>
              </div>
              <div className="rec-scenario">
                <b>Suggested action</b><br/>{r.suggested_action}
              </div>
              <div className="rec-scenario">
                Threshold: <b>{r.configured_threshold ?? "Not specified"}</b>
              </div>
              <div className="rec-meta">
                <span><Lightbulb size={14}/> {r.advisory_only ? "Advisory only" : "Review action classification"}</span>
              </div>
            </div>
          </Panel>)}
        </div>
        {!rows.length && <div className="empty-note">No recommendations match these filters.</div>}
      </>
    }
  </>;
}
