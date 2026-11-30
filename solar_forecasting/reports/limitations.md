# Limitations and Data Required to Improve the Model

1. No measured rooftop PV generation labels exist in the Phase 02 handoff; supervised accuracy metrics cannot be computed.
2. No verified rooftop or cluster installed capacities exist. The 1/5/10 kWp values are illustrative scenarios only.
3. The weather series is one representative Bhubaneswar query point, not five independently observed urban-cluster weather series.
4. GHI is used as a proxy for plane-of-array irradiance. Rooftop tilt, azimuth, shading and POA irradiance are unknown.
5. PR, NOCT and temperature coefficient are generic configurable assumptions, not site- or module-calibrated.
6. Open-Meteo archive and NASA POWER are model/reanalysis products, not ground truth. They are retained separately; their UTC timestamp grids do not exactly align.
7. The supplied Phase 02 forecast was retrieved on 2026-11-28 14:47:45 UTC. It is stale for current operational use and is not used for a live forecast.
8. No local load, net-meter export, battery, curtailment, feeder or transformer measurements are supplied. Grid injection is out of scope for Phase 03.

Needed for validation: timestamped inverter AC power, verified DC/AC capacity, module/inverter model, array tilt and azimuth, shading/soiling metadata, meter time zone and interval definition, site coordinates, and a sufficiently long synchronized history. For ML, split chronologically and retain a final untouched test period.
