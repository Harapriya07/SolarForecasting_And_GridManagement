from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import pandas as pd

from .config import get_paths, load_config
from .engine import aggregate_consumption, aggregate_generation, build_registry, calculate_injection, save_csv, validate_outputs, variability_metrics, status_summary, select_reference_generation
from .loader import load_phase03_generation, load_phase04_consumption, make_fallback_generation
from .visuals import make_visualizations

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
LOG = logging.getLogger(__name__)


def run() -> dict:
    paths = get_paths()
    cfg = load_config(paths.config_file)
    paths.output_dir.mkdir(parents=True, exist_ok=True)
    paths.visualization_dir.mkdir(parents=True, exist_ok=True)

    generation_raw, gen_meta = load_phase03_generation(paths.project_root, float(cfg["engine"]["reference_pv_capacity_kwp"]))
    if generation_raw.empty:
        generation_raw = make_fallback_generation(cfg)
        LOG.warning("Phase 03 generation input unavailable; using deterministic synthetic fallback.")
    reference = select_reference_generation(generation_raw, float(cfg["engine"]["reference_pv_capacity_kwp"]))

    consumption_raw, cons_meta = load_phase04_consumption(paths.project_root)
    if not consumption_raw.empty:
        LOG.info("Phase 04 consumption source found but feeder scaling is applied from Phase 08 configuration.")
    else:
        LOG.warning("Phase 04 consumption input unavailable; using configured synthetic feeder demand profile.")

    registry = build_registry(cfg)
    generation = aggregate_generation(reference, registry, cfg)
    timestamps = reference["timestamp"]
    consumption = aggregate_consumption(timestamps, cfg)
    injection = calculate_injection(generation, consumption, cfg)
    injection_with_ramp = __import__("src.engine", fromlist=["add_ramp_rate"]).add_ramp_rate(injection)
    metrics = variability_metrics(injection)
    summary = status_summary(injection)
    validation = validate_outputs(registry, generation, injection, cfg)

    save_csv(registry, paths.output_dir / "feeder_rooftop_registry.csv")
    save_csv(generation, paths.output_dir / "feeder_generation_timeseries.csv")
    save_csv(consumption, paths.output_dir / "feeder_consumption_timeseries.csv")
    save_csv(injection_with_ramp, paths.output_dir / "feeder_injection_timeseries.csv")
    save_csv(metrics, paths.output_dir / "feeder_variability_metrics.csv")
    save_csv(summary, paths.output_dir / "feeder_status_summary.csv")
    make_visualizations(injection, metrics, paths.visualization_dir)

    metadata = {
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(paths.project_root),
        "phase_08_directory": str(paths.phase_dir),
        "input_files": {"phase_03_generation": gen_meta, "phase_04_consumption": cons_meta, "phase_05_variability": {"source": "Not required for primary calculation; Phase 08 recomputes timestamp-aware feeder metrics from aggregated injection."}},
        "selected_pv_capacity_scenarios_kwp": cfg["engine"]["selected_pv_capacity_scenarios_kwp"],
        "selected_consumption_scenarios": cfg["engine"]["selected_consumption_scenarios"],
        "assumptions": cfg["consumption"],
        "feeder_configuration": cfg["feeders"],
        "row_counts": {"registry": len(registry), "generation": len(generation), "consumption": len(consumption), "injection": len(injection), "metrics": len(metrics), "status_summary": len(summary)},
        "validation": validation,
        "scientific_integrity_note": "All feeder entities, installation rosters, demand profiles and aggregation results are simulated estimates. They are not measured rooftop, household, feeder or DISCOM telemetry.",
    }
    with (paths.output_dir / "aggregation_run_metadata.json").open("w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2, default=str)
    if not validation["passed"]:
        raise RuntimeError(f"Validation failed: {validation}")
    LOG.info("Phase 08 completed successfully. Outputs: %s", paths.output_dir)
    return metadata


if __name__ == "__main__":
    run()
