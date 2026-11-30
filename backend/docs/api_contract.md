# API Contract — Phase 06

Base prefix: `/api/v1`. All endpoints currently use GET and return JSON. List endpoints return arrays and accept `limit` (default 500, maximum 5000) where documented in OpenAPI.

## GET /health
Returns `{ "status": "ok", "database": "connected" }` after a database connectivity query.

## GET /clusters
Returns cluster code, name, city/state, description and data-scope label.

## GET /forecasts/generation
Optional query parameters: `cluster_code`, `start`, `end`, `capacity_kw`, `limit`.

## GET /forecasts/injection
Optional query parameters: `cluster_code`, `start`, `end`, `capacity_kw`, `consumption_scenario`, `limit`.

## GET /variability/events
Optional query parameters: `cluster_code`, `priority_class`, `limit`. `priority_class` filters the event classification string.

## GET /variability/metrics
Optional query parameters: `cluster_code`, `capacity_kw`, `consumption_scenario`, `limit`. Returns per-capacity/per-load-scenario metrics from Phase 05.

## GET /recommendations
Optional query parameters: `cluster_code`, `priority`, `consumption_scenario`, `limit`.

## GET /dashboard/summary
Optional query parameter: `cluster_code`. Returns record counts, injection status counts, recommendation priority counts and a data-interpretation notice.

Unknown cluster codes return HTTP 404. Invalid query types/ranges are rejected by FastAPI validation. The API is read-only in this phase.
