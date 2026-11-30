# Phase 10 — Electrical Voltage-Risk Estimation and Distribution Feeder Analysis Engine

## Purpose
Phase 10 is an assumption-driven electrical feeder voltage-risk estimation prototype. It consumes the executed Phase 09 five-minute synthetic cloud-transient scenarios and estimates voltage profiles on five hypothetical balanced radial feeders.

**Important:** the five feeder topologies, line parameters, source assumptions, power factors and voltage thresholds are hypothetical engineering screening assumptions. They are not Bhubaneswar DISCOM measurements, verified feeder designs, conductor records, transformer data or regulatory compliance determinations. Voltage values are calculated estimates, not measured telemetry.

The model is intentionally a simplified balanced linearized DistFlow-style screening model. It is not a full unbalanced distribution power-flow solver and is not a substitute for OpenDSS, GridLAB-D, or a validated utility engineering study.

## Inputs inspected / consumed
Phase 10 reads the live outputs of the preceding phases without modifying them:

- `../phase_09_cloud_transient_simulation/data/output/cloud_adjusted_injection_timeseries.csv`
- `../phase_09_cloud_transient_simulation/data/output/baseline_high_resolution_timeseries.csv`
- `../phase_09_cloud_transient_simulation/data/output/cloud_attenuation_timeseries.csv` when present
- `../phase_09_cloud_transient_simulation/data/output/cloud_event_registry.csv` when present
- `../phase_08_feeder_aggregation/data/output/feeder_rooftop_registry.csv` for upstream context/configuration validation when available

The primary electrical input is the Phase 09 cloud-adjusted injection file. Baseline values are read from the same Phase 09 scenario dimensions. No many-to-many scenario merge is used: scenario records are keyed by timestamp, feeder, PV scenario and consumption scenario and duplicates are rejected.

Expected Phase 09 scenario columns include timestamp, feeder_id, pv_scenario_kwp, consumption_scenario, baseline_generation_kw, cloud_adjusted_generation_kw, consumption_kw, baseline_net_injection_kw and cloud_net_injection_kw.

## Folder structure

```text
phase_10_voltage_risk_estimation/
├── README.md
├── requirements.txt
├── config/
│   ├── network_config.json
│   ├── voltage_thresholds.json
│   └── simulation_config.json
├── data/
│   ├── input/
│   └── output/
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data_loader.py
│   ├── network_model.py
│   ├── electrical_model.py
│   ├── voltage_estimator.py
│   ├── risk_classifier.py
│   ├── sensitivity_analysis.py
│   ├── validation.py
│   ├── visualizations.py
│   └── main.py
├── scripts/
│   ├── __init__.py
│   └── run_voltage_analysis.py
├── tests/
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_network_model.py
│   ├── test_electrical_model.py
│   ├── test_voltage_estimator.py
│   ├── test_risk_classifier.py
│   ├── test_sensitivity.py
│   └── test_validation.py
├── visualizations/
└── reports/
```

## Electrical model

The feeders are balanced three-phase radial chains. Each segment has a length and per-phase conductor R/X values. Total three-phase downstream real and reactive power are used in the linearized voltage-drop relationship:

`ΔV_LL ≈ (R P + X Q) / V_LL`

where R and X are the per-phase conductor impedances for the segment, P is total three-phase real power in watts, Q is total three-phase reactive power in vars, and V_LL is nominal line-to-line voltage in volts.

Derivation: the per-phase approximation is `ΔV_phase ≈ (R P_phase + X Q_phase)/V_phase`; under balanced three-phase conditions, `P_phase=P/3`, `Q_phase=Q/3`, and `V_phase=V_LL/sqrt(3)`. Multiplying the phase drop by `sqrt(3)` gives the stated line-to-line expression.

Sign convention:

- Positive P = downstream consumption.
- Negative P = net active-power export from the feeder section toward the source.
- Positive Q = reactive demand.
- Negative Q = reactive injection.
- PV generation therefore enters the net P balance with a negative sign.

Voltage is propagated from the source bus downstream. A configurable source impedance is applied before the first feeder segment. The linearized denominator remains the nominal V_LL; this is deliberate and documented rather than mixing kV and V or using an iterative power-flow equation without solving it.

## Reactive power

For constant-power-factor load:

`Q_load = P_load × tan(acos(pf_load))`

PV reactive behavior is configurable through inverter power factor. The default is unity power factor, so PV contributes zero reactive power. A configurable support factor can be enabled for sensitivity experiments, but it must not be interpreted as measured inverter behavior.

## Voltage risk screening

Default thresholds are deliberately labelled illustrative screening thresholds:

- NORMAL: 0.97–1.03 p.u.
- LOW_VOLTAGE_WARNING: 0.95–<0.97 p.u.
- LOW_VOLTAGE_CRITICAL: <0.90 p.u.
- HIGH_VOLTAGE_WARNING: >1.03–1.05 p.u.
- HIGH_VOLTAGE_CRITICAL: >1.10 p.u.

Values between 0.90 and 0.95 p.u., and 1.05 to 1.10 p.u., are classified as warning in the implementation. These are prototype thresholds, not claims about Indian statutory limits.

## Sensitivity analysis

The engine varies hypothetical assumptions around the configured baseline:

- line resistance multiplier
- line reactance multiplier
- line length multiplier
- source voltage
- load power factor
- PV inverter power factor
- PV generation/penetration multiplier

Sensitivity outputs are scenario experiments, not calibration or field validation.

## Outputs

`data/output/` contains:

- `network_configuration_registry.csv`
- `voltage_estimation_timeseries.csv`
- `voltage_risk_metrics.csv`
- `voltage_risk_event_log.csv`
- `cloud_voltage_impact.csv`
- `feeder_voltage_comparison.csv`
- `voltage_sensitivity_results.csv`
- `voltage_validation_report.json`
- `simulation_run_metadata.json`

The voltage time series includes timestamp, feeder, bus, PV/consumption scenario, active/reactive power, voltage, per-unit voltage, percentage deviation and risk classification for both baseline and cloud-adjusted conditions.

## Visualizations

The engine produces voltage profiles, baseline/cloud comparisons, risk distribution, feeder minimum/maximum comparisons, cloud impact, R/X sensitivity, PV penetration sensitivity and load-power-factor sensitivity. Every chart carries:

`Assumption-driven voltage-risk simulation — not measured grid telemetry.`

## Execution on Windows

From the repository root:

```powershell
cd "C:\Users\HARAPRIYA\Downloads\SolarForecast"
cd .\phase_10_voltage_risk_estimation
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.main
```

Or:

```powershell
python .\scripts\run_voltage_analysis.py
```

Inspect outputs:

```powershell
Get-ChildItem .\data\output -File | Select-Object Name, Length
Get-ChildItem .\visualizations -File | Select-Object Name, Length
Import-Csv .\data\output\voltage_estimation_timeseries.csv | Select-Object -First 5 | Format-Table
Import-Csv .\data\output\voltage_risk_metrics.csv | Select-Object -First 5 | Format-Table
Import-Csv .\data\output\cloud_voltage_impact.csv | Select-Object -First 5 | Format-Table
```

## Validation and limitations

Serious input errors are not silently repaired. The engine checks timestamps, scenario duplicates, feeder IDs, nonnegative generation/load, injection arithmetic, network topology, parameter ranges, power factors, voltage finiteness, positive voltage, p.u. arithmetic, risk labels and duplicate voltage records.

There is no actual DISCOM feeder topology, feeder conductor record, transformer impedance record, voltage telemetry, inverter reactive telemetry or verified household-level electrical model in this project. Consequently, Phase 10 estimates should be treated as relative stress-test outputs for the hackathon prototype only.
