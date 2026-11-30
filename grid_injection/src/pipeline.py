from pathlib import Path
import pandas as pd
from .utils import load_config, ensure_dirs, project_root
from .data_loader import load_forecast
from .data_validator import normalize_forecast, infer_interval_hours
from .scenario_generator import generate_scenarios
from .injection_summary import build_summary
from .export_analyzer import analyze_export
from .reporting import write_reports, create_visualizations

def run_pipeline(input_path=None):
    root = ensure_dirs()
    config = load_config()
    raw = load_forecast(input_path)
    forecast, mapping = normalize_forecast(raw, config)
    interval = infer_interval_hours(forecast["timestamp"])
    profiles, estimates = generate_scenarios(forecast, config)
    summary = build_summary(estimates)
    analyzed = analyze_export(estimates)

    output = root / "data" / "output"
    estimates.to_csv(output / config["output"]["export_filename"], index=False)
    summary.to_csv(output / config["output"]["summary_filename"], index=False)
    profiles.to_csv(output / config["output"]["profiles_filename"], index=False)
    analyzed.to_csv(output / "injection_time_series_analysis.csv", index=False)

    create_visualizations(estimates, summary, root / "visualizations")
    write_reports(forecast, estimates, summary, mapping, interval, root / "reports")
    return {
        "input_rows": len(raw),
        "forecast_timestamps": int(forecast.timestamp.nunique()),
        "capacity_scenarios": int(forecast.pv_capacity_kw.nunique()),
        "consumption_scenarios": int(profiles.consumption_scenario.nunique()),
        "output_rows": len(estimates),
        "summary_rows": len(summary),
        "interval_hours": interval,
        "output_dir": str(output),
    }

if __name__ == "__main__":
    print(run_pipeline())
