# PostgreSQL setup

Create a database and login role using pgAdmin or `psql` (run these as a PostgreSQL administrator; replace the password):

```sql
CREATE ROLE solar_user WITH LOGIN PASSWORD 'REPLACE_WITH_A_STRONG_PASSWORD';
CREATE DATABASE solar_forecast OWNER solar_user;
```

Set the connection string in `.env`:

```env
DATABASE_URL=postgresql+psycopg://solar_user:REPLACE_WITH_A_STRONG_PASSWORD@localhost:5432/solar_forecast
```

Then from the `phase_06_backend` directory:

```powershell
alembic upgrade head
python -m scripts.seed_database
uvicorn app.main:app --reload
```

Check `http://127.0.0.1:8000/api/v1/health`. Do not put database credentials in GitHub; `.env` is ignored and `.env.example` contains placeholders only.
