# Preprocessing Report

- Historical files standardized: 2
- Rows in primary analysis table: 8784
- Separate historical outputs: 1
- Separate forecast outputs: 1
- Forecast records future-dated at retrieval: 147
- NWIC regional telemetry files profiled but not aligned: 1
- Alignment: No exact common UTC timestamps across historical providers; no cross-provider merge performed. Open-Meteo archive selected as the primary feature table because it provides the complete requested weather/irradiance variable set. Other provider data retained separately.
- Canonical timestamps are timezone-aware UTC instants; local calendar features use Asia/Kolkata.
- Missing values remain missing; no interpolation/imputation is applied.
- Exact duplicate rows are removed; conflicting duplicate timestamps and invalid timestamps are counted and excluded from modelling-ready rows.
- Physical-range violations are nulled in modelling columns; original invalid values and flags are retained. IQR outliers are flagged, not deleted.
- NASA POWER shortwave is reported as hourly Wh/m²; divided by the 1-hour interval to express interval-mean W/m² (same numeric magnitude).
- Open-Meteo archive/forecast radiation is W/m² and represents preceding-hour means; forecast records remain separate from historical records.
- NWIC time strings are parsed for profiling but remain timezone-naive; no alignment or modelling use until timezone and measurand are verified.
- No cluster replication, rooftop generation labels or PV capacities are created.
- Phase 01 README contains an older statement that no raw files were bundled; this supplied project archive does contain four raw files, and their sidecar SHA-256 and byte counts were verified during this run.
