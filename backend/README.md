# Phase 06 — Backend Development

FastAPI + PostgreSQL backend for the rooftop solar generation forecasting and grid-injection variability decision-support prototype.

## Scope

- PostgreSQL schema managed by Alembic and SQLAlchemy 2.x.
- Read APIs for clusters, generation forecasts, estimated injection, variability events, advisory recommendations and dashboard summary.
- CSV seed pipeline consuming validated Phase 04 and Phase 05 outputs.
- Request filters, bounded pagination (`limit`), CORS configuration and database health check.
- Pytest API tests using SQLite so tests do not require a running PostgreSQL server.

## Important data interpretation

The current imported records are associated with one `bhubaneswar_reference` cluster representing the project's representative weather query point. They are **not** five independent measurements for Patia, Chandrasekharpur, Nayapalli, Khandagiri and Saheed Nagar. The generation values are physics-informed forecast estimates; local consumption is synthetic scenario input; net injection is calculated as generation minus local consumption. Recommendations are advisory only. This backend does not expose live feeder telemetry, voltage, transformer loading, reverse power flow or grid-control operations.

## Setup (Windows PowerShell)

```powershell
cd phase_06_backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set a real PostgreSQL connection string. Example:

```env
DATABASE_URL=postgresql+psycopg://solar_user:YOUR_PASSWORD@localhost:5432/solar_forecast
```

Create the PostgreSQL database and role if they do not already exist. Do not commit `.env` or credentials.

## Import Phase 04/05 inputs

The `data/input/` directory already contains the required CSV files copied from the validated Phase 04/05 outputs. If you regenerate those phases, replace these files with the new outputs before reseeding.

```powershell
alembic upgrade head
python -m scripts.seed_database
```

The seed script is designed to avoid duplicate imports when all seeded tables already contain records. For a clean re-import, back up the database first, then clear the phase tables and re-run the script.

## Run the API

```powershell
uvicorn app.main:app --reload
```

- API root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/api/v1/health

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | API/database health |
| GET | `/api/v1/clusters` | Available cluster records |
| GET | `/api/v1/forecasts/generation` | PV generation forecast estimates |
| GET | `/api/v1/forecasts/injection` | Estimated net injection/import/export |
| GET | `/api/v1/variability/events` | Detected variability events |
| GET | `/api/v1/variability/metrics` | Per-scenario variability metrics |
| GET | `/api/v1/recommendations` | Advisory grid-management recommendations |
| GET | `/api/v1/dashboard/summary` | Counts/status summaries for dashboard |

Query filters include `cluster_code`, `start`, `end`, `capacity_kw`, `consumption_scenario`, `priority`, and `limit` where applicable. Date/time query values should be ISO-8601.

Example:

```text
GET /api/v1/forecasts/injection?cluster_code=bhubaneswar_reference&capacity_kw=5&consumption_scenario=MEDIUM&limit=100
```

## Tests

```powershell
python -m pytest -q
```

The tests use a temporary SQLite database and do not modify the configured PostgreSQL database.

## Project structure

```text
phase_06_backend/
├── app/
│   ├── api/routes/       # HTTP routes
│   ├── core/             # Settings
│   ├── db/               # Engine and SQLAlchemy base
│   ├── models/           # Database entities
│   ├── schemas/          # Pydantic response schemas
│   └── main.py
├── alembic/              # Database migrations
├── data/input/           # Phase 04/05 CSV inputs
├── scripts/              # Database seeding
├── tests/
├── .env.example
├── alembic.ini
└── requirements.txt
```

## Phase 06 boundaries

This phase provides persistence and read APIs over existing Phase 03–05 outputs. It does not retrain models, fabricate missing PV labels, infer real household demand, simulate electrical feeder constraints, implement authentication/authorization, or issue control commands. Those are outside the current prototype scope.
