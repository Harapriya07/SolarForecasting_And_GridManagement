# Data Quality Validation — Execution Report

- Generated (UTC): 2026-11-28T14:49:43Z
- Raw files found: 4
- Metadata sidecars found: 4

## Files
- **data\raw\irradiance\solar_rediation_tel_hr_odisha_od_2021_2025.csv** — warning; records=414736
  - No recognized timestamp column or NASA YEAR/MO/DY/HR fields; inspect source schema manually.
- **data\raw\weather\nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31.csv** — valid; records=8784
- **data\raw\weather\open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31.json** — valid; records=8784
- **data\raw\weather\open_meteo_forecast_bhubaneswar_7days.json** — valid; records=168

## Metadata sidecars
- data\raw\metadata\nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31.metadata.json — valid
- data\raw\metadata\open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31.metadata.json — valid
- data\raw\metadata\open_meteo_forecast_bhubaneswar_7days.metadata.json — valid
- data\raw\metadata\solar_rediation_tel_hr_odisha_od_2021_2025.metadata.json — valid
