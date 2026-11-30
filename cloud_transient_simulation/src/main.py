"""CLI entry point for Phase 09."""
from __future__ import annotations

from pathlib import Path
import json
import logging

import pandas as pd

from .config import load_config, load_cloud_events
from .data_loader import (
    load_phase08,
    select_simulation_window,
    combine_scenarios,
)
from .time_resampling import make_high_resolution_baseline
from .transient_engine import run_transient_simulation
from .cloud_model import event_registry
from .validation import validate_highres, validate_events
from .visualizations import make_plots


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

ROOT = Path(__file__).resolve().parent.parent


def main():
    cfg = load_config(ROOT / "config" / "simulation_config.json")
    events = load_cloud_events(ROOT / "config" / "cloud_events.json")

    out = ROOT / "data" / "output"
    out.mkdir(parents=True, exist_ok=True)

    logging.info(
        "Loading Phase 08 data from %s",
        cfg.phase08_output_dir,
    )

    gen, cons = load_phase08(
        cfg.phase08_output_dir,
        cfg.timezone,
    )

    gen, cons = select_simulation_window(
        gen,
        cons,
        cfg.simulation_date,
        cfg.window_hours,
        cfg.timezone,
    )

    combined = combine_scenarios(
        gen,
        cons,
        cfg.pv_capacity_scenarios_kwp,
        cfg.consumption_scenarios,
    )

    baseline = make_high_resolution_baseline(
        combined,
        cfg.resolution_minutes,
    )

    # ------------------------------------------------------------------
    # Build feeder capacity limits from the Phase 08 rooftop registry.
    #
    # The registry contains the feeder-level installed PV capacity and
    # adoption factor. The effective registered capacity is:
    #
    #     effective_capacity = pv_capacity_kwp * adoption_factor
    #
    # Phase 08 generation scenarios are expressed as 1, 5 and 10 kWp
    # scenario multipliers. The 5 kWp scenario is treated as the
    # reference scenario, consistent with the Phase 08 scenario model.
    # ------------------------------------------------------------------

    registry_path = (
        Path(cfg.phase08_output_dir)
        / "feeder_rooftop_registry.csv"
    )

    if not registry_path.exists():
        raise FileNotFoundError(
            f"Phase 08 rooftop registry not found: {registry_path}"
        )

    registry = pd.read_csv(registry_path)

    required_registry_cols = {
        "feeder_id",
        "pv_capacity_kwp",
        "adoption_factor",
    }

    missing_registry_cols = (
        required_registry_cols - set(registry.columns)
    )

    if missing_registry_cols:
        raise ValueError(
            "Phase 08 rooftop registry columns missing: "
            f"{sorted(missing_registry_cols)}"
        )

    registry["pv_capacity_kwp"] = pd.to_numeric(
        registry["pv_capacity_kwp"],
        errors="coerce",
    )

    registry["adoption_factor"] = pd.to_numeric(
        registry["adoption_factor"],
        errors="coerce",
    )

    if registry[
        ["pv_capacity_kwp", "adoption_factor"]
    ].isna().any().any():
        raise ValueError(
            "Phase 08 rooftop registry contains invalid "
            "capacity/adoption values."
        )

    base_effective_capacity = (
        registry.assign(
            effective_capacity_kwp=(
                registry["pv_capacity_kwp"]
                * registry["adoption_factor"]
            )
        )
        .groupby("feeder_id")["effective_capacity_kwp"]
        .sum()
    )

    reference_pv_capacity_kwp = 5.0

    capacity_map = {
        (
            str(feeder_id),
            float(pv_scenario),
        ): float(base_capacity)
        * (
            float(pv_scenario)
            / reference_pv_capacity_kwp
        )
        for feeder_id, base_capacity
        in base_effective_capacity.items()
        for pv_scenario
        in cfg.pv_capacity_scenarios_kwp
    }

    logging.info(
        "Constructed feeder capacity limits for %d feeders "
        "and %d PV scenarios.",
        len(base_effective_capacity),
        len(cfg.pv_capacity_scenarios_kwp),
    )

    df, event_df, metrics, impacts, ranking = (
        run_transient_simulation(
            baseline,
            events,
            cfg,
        )
    )

    validation = validate_highres(
        df,
        capacity_map,
    )

    event_validation = validate_events(
        event_df,
    )

    if (
        not validation["passed"]
        or not event_validation["passed"]
    ):
        if cfg.strict_input_validation:
            raise ValueError(
                f"Validation failed: {validation}; "
                f"events={event_validation}"
            )

        logging.warning(
            "Validation failed but "
            "strict_input_validation=false: %s; events=%s",
            validation,
            event_validation,
        )

    reg = event_registry(
        events,
        cfg.cloud_model["intensity_parameters"],
    )

    reg.to_csv(
        out / "cloud_event_registry.csv",
        index=False,
    )

    event_df.to_csv(
        out / "cloud_attenuation_timeseries.csv",
        index=False,
    )

    df[
        [
            "timestamp",
            "feeder_id",
            "pv_scenario_kwp",
            "consumption_scenario",
            "baseline_generation_kw",
            "consumption_kw",
            "cloud_attenuation_factor",
            "active_event_count",
        ]
    ].to_csv(
        out / "baseline_high_resolution_timeseries.csv",
        index=False,
    )

    df[
        [
            "timestamp",
            "feeder_id",
            "pv_scenario_kwp",
            "consumption_scenario",
            "baseline_generation_kw",
            "cloud_attenuation_factor",
            "cloud_adjusted_generation_kw",
            "generation_reduction_kw",
            "generation_reduction_pct",
        ]
    ].to_csv(
        out / "cloud_adjusted_generation_timeseries.csv",
        index=False,
    )

    df[
        [
            "timestamp",
            "feeder_id",
            "pv_scenario_kwp",
            "consumption_scenario",
            "baseline_generation_kw",
            "cloud_adjusted_generation_kw",
            "consumption_kw",
            "baseline_net_injection_kw",
            "cloud_net_injection_kw",
            "baseline_status",
            "cloud_status",
            "status_changed",
            "active_event_count",
        ]
    ].to_csv(
        out / "cloud_adjusted_injection_timeseries.csv",
        index=False,
    )

    metrics.to_csv(
        out / "cloud_transient_variability_metrics.csv",
        index=False,
    )

    impacts.to_csv(
        out / "cloud_event_impact_summary.csv",
        index=False,
    )

    ranking.to_csv(
        out / "feeder_cloud_impact_ranking.csv",
        index=False,
    )

    make_plots(
        df,
        event_df,
        metrics,
        impacts,
        ROOT / "visualizations",
    )

    meta = {
        "simulation_date": cfg.simulation_date,
        "timezone": cfg.timezone,
        "resolution_minutes": cfg.resolution_minutes,
        "window_hours": cfg.window_hours,
        "phase08_output_dir": str(
            cfg.phase08_output_dir
        ),
        "phase08_input_columns": {
            "generation": list(gen.columns),
            "consumption": list(cons.columns),
        },
        "selected_pv_capacity_scenarios_kwp": list(
            cfg.pv_capacity_scenarios_kwp
        ),
        "selected_consumption_scenarios": list(
            cfg.consumption_scenarios
        ),
        "cloud_seed": cfg.cloud_seed,
        "cloud_events": len(events),
        "assumptions": {
            "hourly_to_five_minute": (
                "Hourly kWh is treated as one-hour average kW "
                "and linearly interpolated; this is synthetic, "
                "not measured five-minute telemetry."
            ),
            "cloud_model": (
                "Smooth piecewise attenuation with configurable "
                "arrival, core and recovery; overlapping events "
                "combine multiplicatively."
            ),
        },
        "row_counts": {
            "baseline": len(baseline),
            "cloud_attenuation": len(event_df),
            "generation": len(df),
            "metrics": len(metrics),
            "event_impacts": len(impacts),
            "ranking": len(ranking),
        },
        "validation": {
            "highres": validation,
            "events": event_validation,
        },
    }

    (
        out / "simulation_run_metadata.json"
    ).write_text(
        json.dumps(
            meta,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    logging.info(
        "Phase 09 completed. Outputs: %s",
        out,
    )


if __name__ == "__main__":
    main()