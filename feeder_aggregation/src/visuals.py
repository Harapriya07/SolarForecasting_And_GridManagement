from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

NOTE = "Simulated estimates — not field measurements"


def make_visualizations(injection: pd.DataFrame, metrics: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    # Use the MEDIUM consumption scenario for compact feeder-comparison charts.
    medium = injection[injection["consumption_scenario"] == "MEDIUM"].copy()
    for capacity in sorted(medium["pv_capacity_scenario_kwp"].unique()):
        d = medium[medium["pv_capacity_scenario_kwp"] == capacity]
        plt.figure(figsize=(11, 5.5))
        for feeder, g in d.groupby("feeder_id"):
            plt.plot(g["timestamp"], g["generation_kwh"], label=feeder)
        plt.title(f"Aggregate Rooftop PV Generation by Feeder — {capacity:g} kWp Scenario")
        plt.xlabel("Time"); plt.ylabel("Estimated generation (kWh per hourly interval)"); plt.legend(); plt.figtext(0.5, 0.01, NOTE, ha="center")
        plt.gcf().autofmt_xdate(); plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(output_dir / f"aggregate_generation_comparison_{capacity:g}kwp.png", dpi=160); plt.close()

        plt.figure(figsize=(11, 5.5))
        for feeder, g in d.groupby("feeder_id"):
            plt.plot(g["timestamp"], g["net_injection_kwh"], label=feeder)
        plt.axhline(0, linewidth=0.8)
        plt.title(f"Net Feeder Injection by Feeder — {capacity:g} kWp / MEDIUM Demand")
        plt.xlabel("Time"); plt.ylabel("Estimated net injection (kWh per hourly interval)"); plt.legend(); plt.figtext(0.5, 0.01, NOTE, ha="center")
        plt.gcf().autofmt_xdate(); plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(output_dir / f"net_injection_timeseries_{capacity:g}kwp.png", dpi=160); plt.close()

    m = metrics[metrics["consumption_scenario"] == "MEDIUM"]
    for col, title, ylabel, filename in [
        ("maximum_generation_kwh", "Feeder-wise Peak Generation", "Peak estimated generation (kWh)", "feeder_peak_generation.png"),
        ("maximum_absolute_ramp_rate_kwh_per_hour", "Feeder-wise Maximum Absolute Ramp Rate", "Maximum absolute ramp (kWh/hour)", "feeder_max_abs_ramp_rate.png"),
    ]:
        plt.figure(figsize=(9, 5))
        for capacity, g in m.groupby("pv_capacity_scenario_kwp"):
            plt.plot(g["feeder_id"], g[col], marker="o", label=f"{capacity:g} kWp")
        plt.title(title); plt.xlabel("Feeder"); plt.ylabel(ylabel); plt.legend(); plt.figtext(0.5, 0.01, NOTE, ha="center"); plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(output_dir / filename, dpi=160); plt.close()

    status = injection.groupby(["feeder_id", "status"], as_index=False).size()
    pivot = status.pivot(index="feeder_id", columns="status", values="size").fillna(0)
    pivot = pivot.reindex(columns=["EXPORT", "IMPORT", "BALANCED"], fill_value=0)
    ax = pivot.plot(kind="bar", figsize=(9, 5))
    ax.set_title("Export / Import / Balanced Interval Distribution")
    ax.set_xlabel("Feeder"); ax.set_ylabel("Number of hourly intervals"); ax.legend(title="Status")
    plt.figtext(0.5, 0.01, NOTE, ha="center"); plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(output_dir / "status_distribution.png", dpi=160); plt.close()

    comparison = medium.groupby(["feeder_id", "pv_capacity_scenario_kwp"], as_index=False)[["generation_kwh", "consumption_kwh"]].mean()
    plt.figure(figsize=(10, 5.5))
    for feeder, g in comparison.groupby("feeder_id"):
        plt.plot(g["pv_capacity_scenario_kwp"], g["generation_kwh"], marker="o", label=f"{feeder} generation")
        plt.plot(g["pv_capacity_scenario_kwp"], g["consumption_kwh"], marker="x", linestyle="--", label=f"{feeder} consumption")
    plt.title("Mean Generation versus Mean Consumption — MEDIUM Demand")
    plt.xlabel("PV capacity scenario (kWp)"); plt.ylabel("Mean estimated hourly energy (kWh)"); plt.legend(ncol=2, fontsize=8); plt.figtext(0.5, 0.01, NOTE, ha="center"); plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(output_dir / "generation_vs_consumption.png", dpi=160); plt.close()
