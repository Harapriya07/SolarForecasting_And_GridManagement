# Source Data Profiling

Files inspected: 4

## solar_rediation_tel_hr_odisha_od_2021_2025.csv

- Rows × columns: 414736 × 20
- Exact duplicate rows: 0
- Timestamp range: 2023-02-19 17:00:00 to 2025-12-31 23:00:00
- Timestamp parse failures: 0

| Column | dtype | Missing | Missing % | Unique |
|---|---|---:|---:|---:|
| SlNo | int64 | 0 | 0.0 | 414736 |
| Station | str | 0 | 0.0 | 27 |
| Agency | str | 0 | 0.0 | 1 |
| State LGD Code | int64 | 0 | 0.0 | 1 |
| State | str | 0 | 0.0 | 1 |
| District LGD Code | int64 | 0 | 0.0 | 18 |
| District | str | 0 | 0.0 | 18 |
| Tehsil | str | 0 | 0.0 | 1 |
| Block | str | 0 | 0.0 | 1 |
| Village | str | 0 | 0.0 | 1 |
| River | str | 0 | 0.0 | 1 |
| Basin | str | 0 | 0.0 | 1 |
| Tributary | str | 0 | 0.0 | 1 |
| Subtributary | str | 0 | 0.0 | 1 |
| SubSubtributary | str | 0 | 0.0 | 1 |
| Local River | str | 0 | 0.0 | 1 |
| Latitude | float64 | 0 | 0.0 | 27 |
| Longitude | float64 | 0 | 0.0 | 27 |
| Data Acquisition Time | str | 0 | 0.0 | 23435 |
| Solar Radiation (Watt/m2) | int64 | 0 | 0.0 | 1009 |

## nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31.csv

- Rows × columns: 8784 × 9
- Exact duplicate rows: 0
- Timestamp range: 2024-01-01 00:00:00+00:00 to 2024-12-31 23:00:00+00:00
- Timestamp parse failures: 0

| Column | dtype | Missing | Missing % | Unique |
|---|---|---:|---:|---:|
| YEAR | int64 | 0 | 0.0 | 1 |
| MO | int64 | 0 | 0.0 | 12 |
| DY | int64 | 0 | 0.0 | 31 |
| HR | int64 | 0 | 0.0 | 24 |
| ALLSKY_SFC_SW_DWN | float64 | 0 | 0.0 | 4215 |
| T2M | float64 | 0 | 0.0 | 2549 |
| RH2M | float64 | 0 | 0.0 | 4744 |
| WS10M | float64 | 0 | 0.0 | 775 |
| PRECTOTCORR | float64 | 0 | 0.0 | 252 |

## open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31.json

- Rows × columns: 8784 × 10
- Exact duplicate rows: 0
- Timestamp range: 2024-01-01 00:00:00 to 2024-12-31 23:00:00
- Timestamp parse failures: 0

| Column | dtype | Missing | Missing % | Unique |
|---|---|---:|---:|---:|
| time | str | 0 | 0.0 | 8784 |
| shortwave_radiation | float64 | 0 | 0.0 | 927 |
| direct_radiation | float64 | 0 | 0.0 | 749 |
| diffuse_radiation | float64 | 0 | 0.0 | 411 |
| direct_normal_irradiance | float64 | 0 | 0.0 | 3285 |
| temperature_2m | float64 | 0 | 0.0 | 275 |
| relative_humidity_2m | int64 | 0 | 0.0 | 84 |
| cloud_cover | int64 | 0 | 0.0 | 101 |
| wind_speed_10m | float64 | 0 | 0.0 | 686 |
| precipitation | float64 | 0 | 0.0 | 101 |

## open_meteo_forecast_bhubaneswar_7days.json

- Rows × columns: 168 × 10
- Exact duplicate rows: 0
- Timestamp range: 2026-11-28 00:00:00 to 2026-12-04 23:00:00
- Timestamp parse failures: 0

| Column | dtype | Missing | Missing % | Unique |
|---|---|---:|---:|---:|
| time | str | 0 | 0.0 | 168 |
| shortwave_radiation | float64 | 0 | 0.0 | 76 |
| direct_radiation | float64 | 0 | 0.0 | 70 |
| diffuse_radiation | float64 | 0 | 0.0 | 62 |
| direct_normal_irradiance | float64 | 0 | 0.0 | 82 |
| temperature_2m | float64 | 0 | 0.0 | 89 |
| relative_humidity_2m | int64 | 0 | 0.0 | 46 |
| cloud_cover | int64 | 0 | 0.0 | 47 |
| wind_speed_10m | float64 | 0 | 0.0 | 133 |
| precipitation | float64 | 0 | 0.0 | 1 |
