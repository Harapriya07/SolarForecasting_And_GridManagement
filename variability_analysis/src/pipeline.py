from pathlib import Path
import yaml
import pandas as pd
from .analysis import load_and_validate, analyze
from .plots import make_plots

ROOT=Path(__file__).resolve().parents[1]
def run():
    cfg=yaml.safe_load((ROOT/"config/variability_config.yaml").read_text(encoding="utf-8"))
    inp=ROOT/"data/input/grid_injection_estimates.csv"
    df=load_and_validate(inp)
    metrics,ramps,events,peaks,comparison,recs=analyze(df,cfg)
    out=ROOT/"data/output"; out.mkdir(parents=True,exist_ok=True)
    metrics.to_csv(out/"variability_metrics.csv",index=False)
    ramps.to_csv(out/"ramp_rate_analysis.csv",index=False)
    events.to_csv(out/"fluctuation_events.csv",index=False)
    peaks.to_csv(out/"peak_period_analysis.csv",index=False)
    comparison.to_csv(out/"scenario_variability_comparison.csv",index=False)
    recs.to_csv(out/"grid_management_recommendations.csv",index=False)
    make_plots(ramps,metrics,events,peaks,recs,ROOT/"visualizations")
    write_reports(df,metrics,events,recs)
    return {"input_rows":len(df),"scenario_combinations":len(metrics),
        "event_rows":len(events),"recommendations":len(recs),
        "visualizations":len(list((ROOT/"visualizations").glob("*.png"))),
        "output_dir":str(out)}

def write_reports(df,metrics,events,recs):
    reports=ROOT/"reports"; reports.mkdir(exist_ok=True)
    (reports/"methodology.md").write_text(
        "# Methodology\n\nFor each PV-capacity and consumption-scenario group, observations are sorted by UTC timestamp. "
        "Injection change is the difference between consecutive net injection values. Ramp rate is that change divided by actual elapsed hours. "
        "The first observation in each group has no preceding interval and therefore has no ramp rate. "
        "Export/import status is independently recalculated from the net-injection sign using the configured tolerance. "
        "Fluctuation thresholds are prototype analysis settings, not official grid standards.\n",encoding="utf-8")
    (reports/"variability_analysis_report.md").write_text(
        f"# Variability analysis report\n\n- Input rows: {len(df)}\n- Scenario combinations: {len(metrics)}\n"
        f"- Detected event rows: {len(events)}\n- Maximum observed absolute ramp rate: {metrics.max_absolute_ramp_rate_kw_per_hour.max():.4f} kW/hour\n"
        f"- Highest scenario injection standard deviation: {metrics.std_net_injection_kw.max():.4f} kW\n\n"
        "All values are scenario estimates based on forecast PV generation and illustrative synthetic local consumption, not measured feeder data.\n",encoding="utf-8")
    (reports/"recommendations_report.md").write_text(
        f"# Grid management recommendations\n\nGenerated {len(recs)} advisory recommendation rows. "
        "Each row identifies a scenario, triggering metric, threshold or trigger, reason and suggested action. "
        "Recommendations are decision-support prompts only; they do not control grid equipment or establish actual grid conditions.\n",encoding="utf-8")
    (reports/"data_quality_report.md").write_text(
        f"# Data quality report\n\nValidated {len(df)} rows across {len(metrics)} scenario combinations. "
        "Required values are numeric and non-missing, timestamps are valid UTC values, scenario timestamps are unique and regular, "
        "and net injection reconciles to PV generation minus local consumption.\n",encoding="utf-8")
    (reports/"limitations.md").write_text(
        "# Limitations\n\n- PV generation is a physics-informed forecast estimate, not inverter-measured output.\n"
        "- LOW/MEDIUM/HIGH local consumption profiles are synthetic assumptions, not measured demand.\n"
        "- PV capacities are hypothetical scenarios, not verified rooftop inventories.\n"
        "- No synchronized net-meter, feeder, voltage, transformer, battery, curtailment or loss measurements are available.\n"
        "- No actual feeder congestion, voltage violation, reverse power flow or grid instability can be inferred.\n"
        "- Thresholds are prototype analysis settings, not official electricity-grid standards.\n",encoding="utf-8")

if __name__=="__main__":
    print(run())
