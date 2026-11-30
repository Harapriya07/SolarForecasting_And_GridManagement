# Phase 08 input inspection used for Phase 09 design

The Phase 08 schema supplied for this implementation is:

## Generation

`feeder_generation_timeseries.csv`

Columns:

- `timestamp`
- `feeder_id`
- `pv_scenario_kwp`
- `generation_kwh`

## Consumption

`feeder_consumption_timeseries.csv`

Columns:

- `timestamp`
- `feeder_id`
- `consumption_scenario`
- `consumption_kwh`

The five feeders are FDR-01 through FDR-05. PV scenarios are 1, 5 and 10 kWp. Consumption scenarios are LOW, MEDIUM and HIGH.

The Phase 08 timestamps observed in the supplied execution output are hourly and the values are labelled kWh. Phase 09 therefore treats each hourly kWh value as an hourly-average kW value for interpolation over a one-hour interval. This does not create measured five-minute telemetry.

## Important integrity finding

The Phase 08 output used for the development/integration check contains generation values above the nominal aggregate participating PV capacity inferred from `feeder_rooftop_registry.csv` for some feeder/scenario combinations. For example, the packaged Phase 08 output contains a maximum of about 93.13 kWh for FDR-04 under the 10 kWp scenario, while the registry's adoption-adjusted aggregate capacity is about 50.4 kWp.

Phase 09 deliberately treats this as a serious validation failure rather than silently clipping the generation. This protects scientific integrity. The Phase 09 default is strict validation, so a full simulation run should stop until the Phase 08 capacity interpretation is resolved or the configuration explicitly changes the capacity-validation assumption.

This finding concerns the packaged Phase 08 output available to the development environment; the user's local Windows Phase 08 output should be rechecked by the Phase 09 loader when the engine is run there.
