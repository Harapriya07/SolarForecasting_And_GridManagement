# Phase 07 — SolarGrid Frontend

Responsive React + Vite frontend for the Bhubaneswar rooftop solar forecasting and grid-injection variability project.

## Included
- Seven routed pages: Overview, Solar Forecasting, Grid Injection, Variability Analysis, Recommendations, Urban Clusters, Data & Methodology.
- Responsive navy sidebar / light analytics workspace design system.
- Recharts visualizations, scenario selectors, event/recommendation tables and OpenStreetMap cluster context.
- API helper prepared for the Phase 06 FastAPI backend.

## Run locally

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Open the local URL printed by Vite.

## Production build

```powershell
npm run build
npm run preview
```

## Important phase boundary
Phase 07 is frontend implementation only. Dashboard preview values are explicitly illustrative UI data. Phase 09 will wire pages to the Phase 06 API (`/api/v1`). No fabricated live readings are presented. The urban cluster map uses approximate contextual markers and does not claim independent measured cluster datasets.

## Backend API contract
Base URL: `VITE_API_BASE_URL` (default `http://127.0.0.1:8000/api/v1`). Phase 06 endpoints include `/health`, `/clusters`, `/forecasts/generation`, `/forecasts/injection`, `/variability/events`, `/variability/metrics`, `/recommendations`, and `/dashboard/summary`.
