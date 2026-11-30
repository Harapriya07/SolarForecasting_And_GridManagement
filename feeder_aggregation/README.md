# SolarGrid — Phase 08 Feeder-Level Rooftop Solar Aggregation Engine

## Objective

Phase 08 aggregates multiple **hypothetical** rooftop PV installations into five simulated feeder zones and estimates aggregate PV generation, synthetic local demand, net feeder injection, export/import/balanced behaviour, and timestamp-aware variability metrics.

The feeder identifiers `FDR-01` through `FDR-05` are simulation entities. They are **not verified DISCOM feeder boundaries or actual feeder identifiers**.

No result in this phase should be interpreted as measured rooftop inverter generation, measured household consumption, measured feeder load, or measured reverse power flow.

## Folder structure

```text
phase_08_feeder_aggregation/
├── config/
│   └── feeder_config.json
├── data/
│   ├── input/                 # Optional local Phase 08 inputs
│   └── output/                # Generated CSV/JSON results
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── loader.py
│   ├── engine.py
│   ├── visuals.py
│   └── main.py
├── tests/
│   └── test_engine.py
├── visualizations/
├── requirements.txt
└── README.md
```

## Input datasets

When the engine is run from the user's SolarGrid repository, it searches recursively for CSV files under:

- `../phase_03_solar_forecasting/` — primary PV generation source.
- `../phase_04_grid_injection/` — optional consumption source discovery.
- `../phase_05_variability_analysis/` — recorded in metadata for traceability, but Phase 08 recomputes feeder metrics from its own aggregated injection series so that feeder-level calculations are not accidentally inherited from a representative rooftop.

The loader identifies timestamp, generation, capacity and scenario columns using conservative column-name matching. It does not alter the source datasets.

### Inspection limitation for this delivery

The supplied execution environment did not contain the user's Windows repository at `C:\Users\HARAPRIYA\Downloads\SolarForecast` and did not expose the actual Phase 03/04/05 CSV files. Therefore, the implementation was executed with its documented deterministic synthetic fallback. On the user's machine, the loader will prefer usable Phase 03 data automatically.

If a Phase 03 file is found, it is used as the primary generation source. If no usable Phase 03 generation CSV is found, a deterministic 14-day hourly fallback is generated and the metadata explicitly records that fallback.

## Feeder configuration

`config/feeder_config.json` contains all feeder-level assumptions. Engine code does not hardcode the five feeder rosters.

Each feeder defines:

- `feeder_id`
- `households` — illustrative household count used only for synthetic demand scaling.
- `rooftops` — number of hypothetical installations.
- `adoption_factor` — fraction of configured installation capacity treated as participating in the scenario; it is applied exactly once.
- `capacity_distribution_kwp` — illustrative PV capacity pattern repeated across the configured rooftop count.

Changing these values changes the simulation without changing Python source code.

## Generation methodology

For a reference Phase 03 capacity scenario `C_ref`:

`generation_per_kWp(t) = reference_generation(t) / C_ref`

For installation `i`:

`installation_generation_i(t) = generation_per_kWp(t) × installation_capacity_i × adoption_factor_i`

Then:

`feeder_generation_f(t) = Σ installation_generation_i(t)`

The 1, 5 and 10 kWp scenarios are treated as **alternative capacity scenarios**, not summed together as if they were simultaneous physical installations.

The default reference scenario is 5 kWp. If Phase 03 provides a matching capacity column, rows for that capacity are selected. Generation is required to be non-negative.

## Consumption methodology

Demand is explicitly synthetic. The default assumptions are:

- 8.0 kWh/day per illustrative household at the MEDIUM scenario baseline.
- LOW = 0.75 × MEDIUM.
- MEDIUM = 1.00 × MEDIUM.
- HIGH = 1.30 × MEDIUM.
- Each feeder's household count scales its total daily demand.
- A 24-hour normalized profile allocates daily demand to hourly intervals.

Thus, feeder demand is **not** copied from a representative rooftop. It is scaled from the configured household count and scenario multiplier.

## Net injection

`net_injection(t) = aggregate_generation(t) − synthetic_local_consumption(t)`

Classification uses the configurable `balance_tolerance_kwh`:

- `EXPORT`: net injection > tolerance.
- `IMPORT`: net injection < -tolerance.
- `BALANCED`: absolute net injection ≤ tolerance.

These are estimated simulation states, not measured power-flow states.

## Variability methodology

For consecutive observations:

`elapsed_hours = (timestamp_t − timestamp_(t−1)) / 3600`

`ramp_rate = (net_injection_t − net_injection_(t−1)) / elapsed_hours`

The implementation rejects non-positive elapsed intervals for ramp calculation and leaves the first observation as NaN. Metrics include maximum absolute ramp and average absolute ramp. They are timestamp-aware and therefore do not silently treat irregular intervals as one hour.

The reported ramp is in **kWh/hour for the hourly energy-interval representation** used by this model. It is not a minute-level fluctuation metric.

## Validation

The engine checks for:

- invalid/negative configured capacities;
- negative generation;
- duplicate feeder/timestamp/scenario records;
- missing timestamps;
- invalid status labels;
- generation exceeding the configured hourly capacity bound;
- status classification inconsistent with the configured tolerance.

Serious validation failures stop the run rather than being silently repaired.

## Running

From inside `phase_08_feeder_aggregation`:

```powershell
python -m src.main
```

Run tests:

```powershell
pytest -q
```

## Outputs

`data/output/` contains:

1. `feeder_rooftop_registry.csv` — hypothetical installation roster.
2. `feeder_generation_timeseries.csv` — feeder-level PV generation.
3. `feeder_consumption_timeseries.csv` — synthetic feeder demand.
4. `feeder_injection_timeseries.csv` — generation, demand, net injection, status and timestamp-aware ramp fields.
5. `feeder_variability_metrics.csv` — feeder/scenario variability metrics.
6. `feeder_status_summary.csv` — export/import/balanced interval counts and percentages.
7. `aggregation_run_metadata.json` — source discovery, assumptions, row counts and validation result.

`visualizations/` contains six required chart families. Every chart includes a visible simulated-estimates note.

## Example interpretation

If a feeder has positive `net_injection_kwh` for an interval, the model estimates that simulated PV generation exceeds simulated local demand in that interval. A larger positive value means a larger modeled export surplus. This does **not** establish actual reverse power flow on a physical feeder.

A high maximum absolute ramp indicates that the model's estimated feeder net injection changes rapidly between consecutive observations. It is useful for comparing simulated feeder scenarios, not for claiming measured operational variability.

## Reproducibility

No random number generator is used. Given the same configuration and source CSVs, the aggregation calculations are deterministic. The metadata run timestamp changes on every execution, but calculated CSV values do not.

## Known limitations

- Five feeders are hypothetical simulation zones.
- Rooftop rosters are illustrative, not surveyed installations.
- Consumption is synthetic.
- Weather/generation inputs may be model/reanalysis/forecast-derived rather than measured rooftop irradiance.
- The fallback PV profile is intentionally illustrative and should not be presented as a calibrated Bhubaneswar irradiance model.
- No inverter telemetry, feeder telemetry, verified topology, or measured household demand is available in the supplied execution environment.
