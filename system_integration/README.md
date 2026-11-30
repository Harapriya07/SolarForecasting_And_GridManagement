# Phase 12 — SolarGrid System Integration

This package integrates the existing Phase 06 FastAPI backend and Phase 07 React/Vite frontend with the existing Phase 08–11 simulation outputs.

## Architecture

- Phase 06 remains the database-backed API for Phases 03–05.
- Phase 08–11 outputs remain CSV-backed and are exposed through bounded, filtered FastAPI read services.
- Large simulation CSVs are not inserted wholesale into PostgreSQL.
- API responses are capped at 1,000 rows per request.
- CSVs are scanned in chunks to avoid repeated browser-sized payloads.
- The frontend reuses the existing Shell, visual identity, Recharts, and seven original pages and adds feeder, cloud, voltage-risk, and grid-action sections.

## Data classifications

- Phase 08: Feeder-level aggregation using hypothetical feeder zones and rooftop installation scenarios.
- Phase 09: Synthetic five-minute cloud-transient simulation.
- Phase 10: Assumption-driven feeder voltage-risk screening engine.
- Phase 11: Assumption-driven grid-action simulation and decision-support prototype.

These outputs are not DISCOM telemetry, measured voltage, measured rooftop generation, physical inverter/battery control, or utility-grade power-flow validation.

## Configuration

Set `SOLARGRID_PHASE_ROOT` in the backend environment to the repository root containing `phase_08_feeder_aggregation` through `phase_11_grid_action_simulation`.

Example:

`SOLARGRID_PHASE_ROOT=C:\Users\HARAPRIYA\Downloads\SolarForecast`

The backend still uses the existing `DATABASE_URL` and SQLAlchemy/Alembic configuration.

## API

All routes are under `/api/v1` and preserve the existing Phase 06 endpoints. New integration routes are grouped as:

- `/feeders/*`
- `/cloud/*`
- `/voltage/*`
- `/grid-actions/*`
- `/integration/data-availability`

Timeseries and table endpoints accept `feeder_id`, `pv_capacity_kwp`, `consumption_scenario`, `start`, `end`, `limit`, and `offset` where the source schema supports those dimensions.

## Tests

Run the Phase 06 suite plus integration endpoint tests:

`python -m pytest -q`

Frontend production build:

`npm run build`

