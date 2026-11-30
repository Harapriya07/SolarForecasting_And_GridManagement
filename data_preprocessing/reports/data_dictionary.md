# Data Dictionary

## Dataset schemas

### Primary Open-Meteo archive

| Column | Definition | Unit / type |
|---|---|---|
| `timestamp_utc` | Canonical timestamp instant | timezone-aware UTC; dtype `datetime64[us, UTC]` |
| `timestamp_local` | Local reporting timestamp | Asia/Kolkata; dtype `datetime64[us, Asia/Kolkata]` |
| `ghi_w_m2__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Global horizontal shortwave irradiance | W/m²; dtype `float64` |
| `dhi_w_m2__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Diffuse horizontal irradiance | W/m²; dtype `float64` |
| `dni_w_m2__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Direct normal irradiance | W/m²; dtype `float64` |
| `temperature_c__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | 2 m air temperature | °C; dtype `float64` |
| `relative_humidity_pct__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Relative humidity | %; dtype `float64` |
| `cloud_cover_pct__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Total cloud cover | %; dtype `float64` |
| `wind_speed_ms__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | 10 m wind speed | m/s; dtype `float64` |
| `precipitation_mm__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Precipitation accumulation | mm per source interval; dtype `float64` |
| `data_classification__open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31` | Source/provenance or quality field | str; dtype `str` |
| `hour_of_day` | Local hour of day | integer, 0–23; dtype `int32` |
| `day_of_year` | Local day of year | integer, 1–366; dtype `int32` |
| `month` | Local calendar month | integer, 1–12; dtype `int32` |
| `day_of_week` | Local weekday; Monday=0 | integer, 0–6; dtype `int32` |
| `is_weekend` | Weekend indicator | 0/1; dtype `int8` |
| `hour_sin` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `hour_cos` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `day_of_year_sin` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `day_of_year_cos` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `ghi_lag_1h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_2h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_3h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_24h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_rolling_mean_3h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_3h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_6h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_6h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_24h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_24h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |

### nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31

| Column | Definition | Unit / type |
|---|---|---|
| `timestamp_source` | Source/provenance or quality field | datetime64[us]; dtype `datetime64[us]` |
| `timestamp_utc` | Canonical timestamp instant | timezone-aware UTC; dtype `datetime64[us, UTC]` |
| `timestamp_local` | Local reporting timestamp | Asia/Kolkata; dtype `datetime64[us, Asia/Kolkata]` |
| `ghi_w_m2` | Global horizontal shortwave irradiance | W/m²; dtype `float64` |
| `temperature_c` | 2 m air temperature | °C; dtype `float64` |
| `relative_humidity_pct` | Relative humidity | %; dtype `float64` |
| `wind_speed_ms` | 10 m wind speed | m/s; dtype `float64` |
| `precipitation_mm` | Precipitation accumulation | mm per source interval; dtype `float64` |
| `source_file` | Source/provenance or quality field | str; dtype `str` |
| `data_classification` | Source/provenance or quality field | str; dtype `str` |
| `source_row_number` | Source/provenance or quality field | int64; dtype `int64` |
| `ghi_w_m2_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `ghi_w_m2_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `ghi_w_m2_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `temperature_c_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `temperature_c_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `temperature_c_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `relative_humidity_pct_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `relative_humidity_pct_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `relative_humidity_pct_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `wind_speed_ms_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `wind_speed_ms_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `wind_speed_ms_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `precipitation_mm_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `precipitation_mm_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `precipitation_mm_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `hour_of_day` | Local hour of day | integer, 0–23; dtype `int32` |
| `day_of_year` | Local day of year | integer, 1–366; dtype `int32` |
| `month` | Local calendar month | integer, 1–12; dtype `int32` |
| `day_of_week` | Local weekday; Monday=0 | integer, 0–6; dtype `int32` |
| `is_weekend` | Weekend indicator | 0/1; dtype `int8` |
| `hour_sin` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `hour_cos` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `day_of_year_sin` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `day_of_year_cos` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `ghi_lag_1h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_2h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_3h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_24h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_rolling_mean_3h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_3h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_6h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_6h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_24h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_24h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |

### open_meteo_forecast_bhubaneswar_7days

| Column | Definition | Unit / type |
|---|---|---|
| `timestamp_source` | Source/provenance or quality field | str; dtype `str` |
| `timestamp_utc` | Canonical timestamp instant | timezone-aware UTC; dtype `datetime64[us, UTC]` |
| `timestamp_local` | Local reporting timestamp | Asia/Kolkata; dtype `datetime64[us, Asia/Kolkata]` |
| `ghi_w_m2` | Global horizontal shortwave irradiance | W/m²; dtype `float64` |
| `dhi_w_m2` | Diffuse horizontal irradiance | W/m²; dtype `float64` |
| `dni_w_m2` | Direct normal irradiance | W/m²; dtype `float64` |
| `temperature_c` | 2 m air temperature | °C; dtype `float64` |
| `relative_humidity_pct` | Relative humidity | %; dtype `float64` |
| `cloud_cover_pct` | Total cloud cover | %; dtype `float64` |
| `wind_speed_ms` | 10 m wind speed | m/s; dtype `float64` |
| `precipitation_mm` | Precipitation accumulation | mm per source interval; dtype `float64` |
| `source_file` | Source/provenance or quality field | str; dtype `str` |
| `data_classification` | Source/provenance or quality field | str; dtype `str` |
| `source_row_number` | Source/provenance or quality field | int64; dtype `int64` |
| `forecast_retrieved_at_utc` | Source forecast retrieval instant | timezone-aware UTC; dtype `datetime64[us, UTC]` |
| `is_future_at_retrieval` | Valid timestamp occurs after forecast retrieval time | boolean; dtype `bool` |
| `ghi_w_m2_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `ghi_w_m2_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `ghi_w_m2_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `dhi_w_m2_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `dhi_w_m2_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `dhi_w_m2_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `dni_w_m2_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `dni_w_m2_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `dni_w_m2_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `temperature_c_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `temperature_c_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `temperature_c_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `relative_humidity_pct_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `relative_humidity_pct_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `relative_humidity_pct_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `cloud_cover_pct_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `cloud_cover_pct_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `cloud_cover_pct_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `wind_speed_ms_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `wind_speed_ms_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `wind_speed_ms_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `precipitation_mm_physical_range_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `precipitation_mm_original_invalid` | Source/provenance or quality field | float64; dtype `float64` |
| `precipitation_mm_statistical_outlier_flag` | Source/provenance or quality field | bool; dtype `bool` |
| `hour_of_day` | Local hour of day | integer, 0–23; dtype `int32` |
| `day_of_year` | Local day of year | integer, 1–366; dtype `int32` |
| `month` | Local calendar month | integer, 1–12; dtype `int32` |
| `day_of_week` | Local weekday; Monday=0 | integer, 0–6; dtype `int32` |
| `is_weekend` | Weekend indicator | 0/1; dtype `int8` |
| `hour_sin` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `hour_cos` | Cyclical local hour encoding | dimensionless; dtype `float64` |
| `day_of_year_sin` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `day_of_year_cos` | Cyclical local day-of-year encoding | dimensionless; dtype `float64` |
| `ghi_lag_1h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_2h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_3h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_lag_24h_w_m2` | Prior available-row irradiance lag | W/m²; dtype `float64` |
| `ghi_rolling_mean_3h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_3h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_6h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_6h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |
| `ghi_rolling_mean_24h_w_m2` | Shifted trailing irradiance mean | W/m²; dtype `float64` |
| `ghi_rolling_std_24h_w2` | Shifted trailing irradiance standard deviation | W/m²; dtype `float64` |

## Provenance and interpretation
- Primary table: Open-Meteo archive at the single representative Bhubaneswar query point.
- NASA POWER is retained as a separate historical table because its UTC hour boundaries do not exactly match Open-Meteo local-time hour boundaries.
- The Open-Meteo forecast table is separate from historical training/EDA data and carries `is_future_at_retrieval` to distinguish future valid times from same-day past hours.
- NWIC readings are not included in the modelling tables.
- No five-cluster measurements, generation labels or capacity values are created.
- See `source_metadata.json` for source URLs, retrieval times, classifications and unit mappings.
