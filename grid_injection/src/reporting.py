from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def create_visualizations(estimates, summary, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    # Use a representative PV capacity for scenario comparison.
    capacity = sorted(estimates.pv_capacity_kw.unique())[0]
    subset = estimates[estimates.pv_capacity_kw == capacity]
    for scenario, group in subset.groupby("consumption_scenario"):
        plt.figure(figsize=(10, 4))
        plt.plot(group.timestamp, group.pv_generation_kw, label="PV generation (kW)")
        plt.plot(group.timestamp, group.local_consumption_kw, label="Illustrative local consumption (kW)")
        plt.title(f"PV generation vs consumption — {scenario}, {capacity:g} kWp")
        plt.xlabel("Forecast timestamp (UTC)")
        plt.ylabel("Power (kW)")
        plt.legend()
        plt.tight_layout()
        plt.savefig(directory / f"generation_vs_consumption_{scenario.lower()}.png", dpi=150)
        plt.close()

        plt.figure(figsize=(10, 4))
        plt.axhline(0, linewidth=1)
        plt.plot(group.timestamp, group.net_grid_injection_kw, label="Estimated net injection (kW)")
        plt.title(f"Scenario-based net grid injection — {scenario}, {capacity:g} kWp")
        plt.xlabel("Forecast timestamp (UTC)")
        plt.ylabel("Estimated net injection (kW)")
        plt.legend()
        plt.tight_layout()
        plt.savefig(directory / f"net_injection_{scenario.lower()}.png", dpi=150)
        plt.close()

    plt.figure(figsize=(10, 5))
    for scenario, group in estimates.groupby("consumption_scenario"):
        grouped = group.groupby("timestamp").net_grid_injection_kw.mean()
        plt.plot(grouped.index, grouped.values, label=scenario)
    plt.axhline(0, linewidth=1)
    plt.title("Estimated injection by illustrative consumption scenario (mean across PV capacities)")
    plt.xlabel("Forecast timestamp (UTC)")
    plt.ylabel("Estimated net injection (kW)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(directory / "consumption_scenario_comparison.png", dpi=150)
    plt.close()

    plt.figure(figsize=(9, 5))
    pivot = summary.groupby("consumption_scenario")[
        ["gross_estimated_export_energy_kwh", "gross_estimated_import_energy_kwh"]
    ].sum()
    pivot.plot(kind="bar")
    plt.title("Scenario-based gross export vs import energy")
    plt.xlabel("Illustrative consumption scenario")
    plt.ylabel("Energy (kWh)")
    plt.tight_layout()
    plt.savefig(directory / "estimated_export_vs_import_energy.png", dpi=150)
    plt.close()

    plt.figure(figsize=(9, 5))
    for cap, group in estimates.groupby("pv_capacity_kw"):
        plt.plot(
            group.groupby("timestamp").net_grid_injection_kw.mean().index,
            group.groupby("timestamp").net_grid_injection_kw.mean().values,
            label=f"{cap:g} kWp"
        )
    plt.axhline(0, linewidth=1)
    plt.title("Estimated injection comparison across PV capacity scenarios")
    plt.xlabel("Forecast timestamp (UTC)")
    plt.ylabel("Estimated net injection (kW)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(directory / "pv_capacity_comparison.png", dpi=150)
    plt.close()

def write_reports(forecast, estimates, summary, mapping, interval, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "methodology.md").write_text(
        "# Methodology\n\n"
        "Net grid injection is estimated as PV generation minus illustrative local consumption. "
        "Positive values indicate estimated surplus/export potential; negative values indicate "
        "estimated import requirement. Energy is calculated using the observed regular timestamp "
        f"interval of {interval:g} hours. Consumption profiles are configurable synthetic assumptions, "
        "not measured demand. No battery, curtailment, electrical losses, or feeder constraints are modelled.\n",
        encoding="utf-8"
    )
    (directory / "scenario_assumptions.md").write_text(
        "# Consumption scenario assumptions\n\n"
        "LOW, MEDIUM and HIGH are illustrative profile labels only. Their base kW values and "
        "hourly multipliers are editable in `config/injection_config.yaml`. They are not calibrated "
        "to measured Bhubaneswar household or cluster demand. The same reference profile is used "
        "across PV capacity scenarios; no independent cluster demand observations are implied.\n",
        encoding="utf-8"
    )
    (directory / "limitations.md").write_text(
        "# Limitations\n\n"
        "- Results are scenario-based estimates, not measured grid export or import.\n"
        "- No actual household consumption, net-meter, battery, curtailment or feeder measurements are available.\n"
        "- No voltage, transformer loading, reverse power flow or grid stability inference is supported.\n"
        "- The shared illustrative load profile is not a verified Bhubaneswar demand curve.\n"
        "- Validation requires synchronized PV inverter generation, bidirectional net-meter readings, "
        "local load measurements and feeder telemetry with known units and timestamps.\n",
        encoding="utf-8"
    )
    (directory / "data_quality_report.md").write_text(
        "# Data quality report\n\n"
        f"- Input forecast rows: {len(forecast)}\n"
        f"- Unique timestamps: {forecast.timestamp.nunique()}\n"
        f"- PV capacity scenarios: {forecast.pv_capacity_kw.nunique()}\n"
        f"- Inferred interval: {interval:g} hours\n"
        f"- Input column mapping: `{mapping}`\n"
        "- Input values were checked for invalid timestamps, missing generation, non-positive capacity, "
        "negative generation and duplicate timestamp/capacity pairs.\n",
        encoding="utf-8"
    )
    (directory / "injection_analysis_report.md").write_text(
        "# Injection analysis report\n\n"
        f"- Scenario-combination rows: {len(estimates)}\n"
        f"- Summary groups: {len(summary)}\n"
        f"- Export-classified rows: {(estimates.injection_status == 'EXPORT').sum()}\n"
        f"- Import-classified rows: {(estimates.injection_status == 'IMPORT').sum()}\n"
        f"- Balanced rows: {(estimates.injection_status == 'BALANCED').sum()}\n\n"
        "All values are illustrative scenario estimates and must not be described as actual grid injection.\n",
        encoding="utf-8"
    )
