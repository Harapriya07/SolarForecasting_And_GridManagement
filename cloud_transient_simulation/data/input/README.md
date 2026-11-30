# Phase 09 input directory

Phase 09 does not copy or modify Phase 08 datasets. By default it reads the live Phase 08 output directory configured in `config/simulation_config.json`:

`../phase_08_feeder_aggregation/data/output/`

Expected files:

- `feeder_generation_timeseries.csv`
- `feeder_consumption_timeseries.csv`

The engine validates the exact observed Phase 08 schemas before processing.
