# Forecasting Methodology

## Decision
A simplified physics-informed PV baseline is implemented. Supervised ML is deferred because the Phase 02 handoff has no measured rooftop PV generation labels or verified installed capacity registry.

## Formula and assumptions

- `T_cell = T_ambient + ((NOCT - 20) / 800) × GHI`
- `f_temp = max(0, 1 + gamma × (T_cell - 25°C))`
- `P_ac_est_kW = min(P_capacity_kWp, P_capacity_kWp × (GHI / 1000 W/m²) × PR × f_temp)`
- `E_interval_kWh = P_ac_est_kW × interval_hours`

Default assumptions: PR 0.80; NOCT 45°C; gamma -0.004 per °C; reference irradiance 1000 W/m²; reference cell temperature 25°C; hourly interval; hypothetical capacity scenarios 1, 5 and 10 kWp.

## Interpretation
GHI is horizontal irradiance. It is not equivalent to plane-of-array irradiance on an unknown rooftop tilt/azimuth. The model omits explicit inverter clipping curves, module-specific electrical parameters, shading, soiling, degradation, snow, wiring losses, curtailment and battery effects. PR partially aggregates generic system losses but is not site-calibrated. Temperature uses ambient temperature plus a NOCT approximation; no module temperature measurements are available.

This is an explainable prototype estimate, not a measured or validated PV forecast. Do not present synthetic scenario output as real installed rooftop generation.
