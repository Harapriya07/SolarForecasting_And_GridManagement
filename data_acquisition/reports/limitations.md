# Phase 01 — Limitations and Data Risks

1. **Spatial resolution:** global weather/reanalysis grids are much coarser than neighbourhoods. Five neighbourhood queries may not provide five independent weather signals. Use one representative weather point and label the data spatially.
2. **Marker coordinates:** neighbourhood coordinates are approximate reference points for visualization only; no official cluster polygons have been acquired.
3. **NWIC telemetry schema:** landing page advertises hourly telemetry CSV resources, but exact variable names, units, station locations, temporal completeness and data quality require raw-file inspection.
4. **NASA POWER:** hourly data are gridded/model-derived. It is not an on-site pyranometer or rooftop sensor.
5. **Open-Meteo:** historical weather is reanalysis/model-derived; forecast is NWP output. It is not ground truth. Its solar radiation values are preceding-hour means; instantaneous variables and regional availability differ.
6. **No confirmed cluster PV inventory:** public OERC figures are TPCODL-wide aggregate records, not pilot-area allocations.
7. **No confirmed hourly cluster load:** later injection analysis must use synthetic scenario profiles unless real interval demand data is obtained.
8. **No confirmed net-meter export:** calculated export is an estimate, not actual grid injection.
9. **No confirmed feeder measurements:** no voltage, reverse-flow or transformer loading claims.
10. **Access restrictions:** IMD may charge for station data; MOSDAC may require registration/approval and data ordering; TPCODL network systems are access-controlled.
11. **Licensing:** confirm source terms/attribution before redistribution or public deployment. Open-Meteo terms vary by use; NWIC resource label is `Other (Open)` but should be reviewed.
12. **Forecast evaluation:** without genuine measured generation targets, no real-world generation accuracy metrics or supervised ML model can be claimed.

## Phase 03 physical baseline recommendation

Use a PV physical baseline with:
- cluster DC installed capacity as a transparent assumed/configured parameter;
- plane-of-array irradiance if defensibly available, otherwise a documented GHI-based approximation;
- performance ratio as an explicit aggregate assumption;
- temperature correction only if suitable temperature and module coefficient inputs are available;
- hourly AC energy output with clear kWh units.

Do not calibrate the model to fabricated target labels. If actual PV generation becomes available, retain chronological train/validation/test splits and compare any ML candidate against this baseline.
