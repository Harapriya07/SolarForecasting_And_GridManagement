# Exploratory Data Analysis

- Primary analysis-ready table rows: 8784
- Primary variables: ghi_w_m2, dhi_w_m2, dni_w_m2, temperature_c, relative_humidity_pct, cloud_cover_pct, wind_speed_ms, precipitation_mm
- Visualizations generated: 56
- Historical sources are analysed separately when exact UTC hourly instants do not coincide; no interpolation or half-hour shifting is applied.
- NASA POWER and Open-Meteo retrospective products are model-derived/reanalysis products, not ground truth.
- NWIC telemetry is profiled separately; timezone is not stated in supplied metadata and its Khordha station is not an urban-cluster measurement.
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31: 8784 rows; variables: ghi_w_m2, dhi_w_m2, dni_w_m2, temperature_c, relative_humidity_pct, cloud_cover_pct, wind_speed_ms, precipitation_mm.
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31: 8784 rows; variables: ghi_w_m2, temperature_c, relative_humidity_pct, wind_speed_ms, precipitation_mm.

## Descriptive statistics (model-derived source data)
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31 GHI: mean 202.6 W/m²; median 10.5; 95th percentile 768.0; maximum 973.0.
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31 mean hourly GHI peaks at local hour 12:00 (690.8 W/m²).
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31 monthly mean GHI (W/m²): 01=172.6, 02=208.1, 03=228.8, 04=265.8, 05=248.9, 06=240.7, 07=198.3, 08=169.7, 09=183.2, 10=185.3, 11=185.2, 12=146.8.
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31 2 m temperature: mean 27.1 °C; range 13.6–41.4 °C.
- open_meteo_archive_bhubaneswar_2024-01-01_2024-12-31 pooled Pearson correlation with GHI: dni_w_m2=0.919, dhi_w_m2=0.838, relative_humidity_pct=-0.723, temperature_c=0.640, wind_speed_ms=0.125, cloud_cover_pct=-0.072, precipitation_mm=0.003. These pooled correlations are descriptive, confounded by hour/season and not causal.
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31 GHI: mean 183.0 W/m²; median 7.4; 95th percentile 727.7; maximum 992.1.
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31 mean hourly GHI peaks at local hour 10:00 (644.8 W/m²).
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31 monthly mean GHI (W/m²): 01=136.5, 02=183.5, 03=208.8, 04=236.4, 05=251.8, 06=215.0, 07=143.2, 08=152.8, 09=177.0, 10=188.0, 11=173.7, 12=132.1.
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31 2 m temperature: mean 27.0 °C; range 8.6–46.2 °C.
- nasa_power_hourly_bhubaneswar_2024-01-01_2024-12-31 pooled Pearson correlation with GHI: relative_humidity_pct=-0.597, temperature_c=0.562, wind_speed_ms=0.087, precipitation_mm=-0.036. These pooled correlations are descriptive, confounded by hour/season and not causal.
