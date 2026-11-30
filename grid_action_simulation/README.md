# Phase 11 — Intelligent Grid-Action Simulation and Decision Support Engine

## Scope

Phase 11 is an **offline, assumption-driven grid-action simulation and decision-support prototype** for SolarGrid. It evaluates configurable candidate interventions against simulated feeder operating conditions inherited from Phase 09 and Phase 10.

It does **not** communicate with physical grid infrastructure, inverter controllers, batteries, SCADA, protection systems, or DISCOM assets. No action is sent to a real feeder.

The five feeder identifiers `FDR-01` through `FDR-05` remain hypothetical simulation zones. Battery systems, inverter capability, operating constraints and action setpoints are hypothetical.

The selected result is the **best-scoring feasible candidate among the configured simulated actions**. It is not a proven globally optimal utility control strategy.

## Prerequisites and inspected interfaces

The implementation was built against the Phase 09 and Phase 10 interfaces established in the project.

Phase 09 primary inputs:

- `phase_09_cloud_transient_simulation/data/output/cloud_adjusted_injection_timeseries.csv`
- `phase_09_cloud_transient_simulation/data/output/baseline_high_resolution_timeseries.csv`

Expected Phase 09 columns include:

- `timestamp`
- `feeder_id`
- `pv_scenario_kwp`
- `consumption_scenario`
- `baseline_generation_kw`
- `cloud_adjusted_generation_kw`
- `consumption_kw`
- `baseline_net_injection_kw`
- `cloud_net_injection_kw`
- `cloud_attenuation_factor` in the baseline high-resolution file

Phase 10 primary input:

- `phase_10_voltage_risk_estimation/data/output/voltage_estimation_timeseries.csv`

Required Phase 10 fields include:

- timestamp, feeder, bus and scenario identifiers
- `condition`
- `load_kw`
- `pv_generation_kw`
- `net_injection_kw`
- `p_downstream_kw`
- `q_downstream_kvar`
- `voltage_v_ll`
- `voltage_pu`
- `voltage_deviation_pct`
- `risk_classification`

Phase 11 validates the Phase 09/10 join by exact timestamp, feeder, PV capacity scenario and consumption scenario. Phase 10 bus records are retained separately; one terminal bus (`B4` by default) is used as the decision-control reference while the action is recalculated across all feeder buses.

The current development environment did not contain the user's Windows repository outputs themselves. Therefore no claim is made that the actual Windows Phase 09/10 CSVs have already been executed by this package. The loader fails clearly if the required prerequisite files are absent or inconsistent.

## Architecture

1. `data_loader.py` — reads and validates Phase 09/10 files.
2. `condition_detector.py` — numerically rechecks voltage, import/export and cloud-drop conditions.
3. `action_generator.py` — creates technically relevant configured candidates for each detected operating condition, always including `NO_INTERVENTION`; every generated candidate is recorded, including infeasible candidates.
4. `action_models.py` — battery SOC and inverter capability calculations.
5. `electrical_recalculation.py` — reproduces the Phase 10 balanced radial linearized DistFlow equations with explicit action injections.
6. `constraint_checker.py` — evaluates hard operational/electrical constraints and records every violation.
7. `objective_function.py` — computes normalized transparent multi-objective scores.
8. `decision_engine.py` — evaluates candidates sequentially and updates battery SOC only after the selected action is committed.
9. `explainability.py` — generates calculation-backed plain-language explanations.
10. `validation.py` — checks output integrity, feasibility and reproducibility-related conditions.
11. `main.py` — orchestrates the complete pipeline.

## Operating-condition detection

The engine can flag multiple conditions simultaneously:

- `HIGH_VOLTAGE_RISK`
- `LOW_VOLTAGE_RISK`
- `HIGH_SOLAR_EXPORT`
- `HIGH_GRID_IMPORT`
- `CLOUD_GENERATION_DROP`
- `NORMAL_OPERATION`

Voltage flags are recomputed from numerical `voltage_pu`, rather than simply trusting the Phase 10 risk label.

Cloud generation drop is calculated as:

`100 × (P_baseline - P_cloud) / P_baseline`

with a safe zero-baseline convention.

The detector does not force mutually exclusive conditions. A timestamp may simultaneously have high voltage risk, high export and cloud-related flags.

## Candidate actions

### NO_INTERVENTION

Always generated. It is the explicit reference case.

It is not falsely declared compliant when its estimated voltage violates hard screening limits.

### ACTIVE_POWER_CURTAILMENT

For a curtailment percentage `c`:

`P_PV,after = P_PV,before × (1 - c/100)`

Curtailment is bounded by the configured maximum and cannot create negative generation.

### BATTERY_CHARGING

Positive battery power is treated as downstream consumption:

`P_net,after = P_PV,after - P_load - P_charge`

SOC update:

`SOC_next = SOC_current + (P_charge × Δt × η_charge) / E_capacity`

### BATTERY_DISCHARGING

Negative battery action power is treated as local generation:

`P_net,after = P_PV,after - P_load + P_discharge`

SOC update:

`SOC_next = SOC_current - (P_discharge × Δt) / (η_discharge × E_capacity)`

The state is sequential. Each feeder/PV/consumption/condition scenario has an independent battery state. The engine does not reset SOC independently at every timestamp.

### REACTIVE_POWER_SUPPORT

Positive Q means reactive absorption/consumption. Negative Q means reactive injection under the Phase 10 sign convention.

The inverter capability is checked with:

`S² = P² + Q²`

The configured minimum power factor and apparent-power rating restrict feasible Q.

The effect on voltage is calculated rather than assumed to be beneficial.

### COMBINED ACTIONS

Configured combinations include:

- battery charging + reactive support
- PV curtailment + reactive support

The combined candidate uses one shared electrical recalculation, so active-power and inverter capability are not evaluated as independent disconnected benefits.

## Electrical model

Phase 11 uses the same mathematical family and sign convention as Phase 10.

For each feeder segment:

`ΔV_LL ≈ (R P + X Q) / V_LL`

where:

- `R` and `X` are per-phase segment impedances in ohms.
- `P` is downstream three-phase active power in kW, with positive load and negative generation.
- `Q` is downstream three-phase reactive power in kvar, with positive consumption and negative injection.
- `V_LL` is nominal line-to-line voltage in volts.

The calculated voltage is propagated from the source through the radial chain `SRC → B1 → B2 → B3 → B4`.

The Phase 10 network assumptions are loaded from:

`phase_10_voltage_risk_estimation/config/network_config.json`

No utility feeder topology or measured electrical parameter is invented by Phase 11.

## Objective function

Lower score is better.

The configured weighted score is:

`Score = Σ(weight_i × normalized_penalty_i) / Σ(weight_i)`

Current normalized terms:

1. Voltage deviation.
2. Voltage-risk severity.
3. Excess export.
4. Excess import.
5. PV curtailment.
6. Battery throughput.
7. Battery degradation proxy.
8. Action complexity.

Each term is scaled to a bounded 0–1 penalty before weighting. The normalization is intentionally transparent and is a screening objective, not a market/economic optimization model.

Only feasible candidates are eligible for selection. If no active candidate is feasible, `NO_INTERVENTION` remains the explicit fallback and its constraint status is retained rather than hidden.

The engine does not claim global optimality; it evaluates the condition-relevant configured candidate set exhaustively. Candidate screening prevents irrelevant control combinations from being evaluated during normal operation.

## Constraint handling

Hard constraints include:

- minimum estimated voltage
- maximum estimated voltage
- maximum PV curtailment percentage
- maximum battery charge power
- maximum battery discharge power
- minimum/maximum battery SOC
- non-negative PV generation
- inverter apparent-power limit
- reactive-power capability
- maximum action count

An invalid candidate is marked `INFEASIBLE` and its violation text is preserved. The candidate is not silently clamped into feasibility.

## Battery assumptions

Default hypothetical battery configuration:

- energy capacity: 20 kWh
- maximum charge: 10 kW
- maximum discharge: 10 kW
- initial SOC: 50%
- minimum SOC: 10%
- maximum SOC: 90%
- charge efficiency: 95%
- discharge efficiency: 95%

These values are simulation assumptions, not records of installed batteries.

## Inverter assumptions

The default aggregate control-equivalent apparent-power rating is 120 kVA. It is deliberately configurable because Phase 09/10 provide feeder-level aggregate PV scenarios rather than individual inverter telemetry.

Reactive support candidates are checked against the same apparent-power constraint after any active-power curtailment.

## Required outputs

Generated under `data/output/`:

1. `detected_operating_conditions.csv`
2. `candidate_action_evaluations.csv`
3. `selected_grid_actions.csv`
4. `before_after_operating_conditions.csv`
5. `battery_soc_timeseries.csv`
6. `action_constraint_violations.csv`
7. `decision_explanations.csv`
8. `action_impact_summary.csv`
9. `decision_engine_validation.json`
10. `simulation_run_metadata.json`

Every decision-oriented CSV retains feeder, timestamp, PV scenario and consumption scenario identifiers. The operating condition is also retained wherever alternatives such as baseline/cloud are evaluated.

## Visualizations

The engine generates:

- before-versus-after voltage
- before-versus-after net injection
- selected action distribution
- battery SOC over time
- PV curtailment impact
- reactive-power support impact
- candidate action score comparison
- feeder-wise simulated risk reduction
- infeasible action counts and reasons

Every chart includes the visible note:

`Simulated grid-action evaluation — not physical control.`

## Configuration

### `config/action_config.json`

Defines candidate action levels, control bus and combined action types.

### `config/battery_config.json`

Defines battery power, energy and SOC limits plus efficiencies.

### `config/constraint_config.json`

Defines hard voltage, battery, PV and inverter limits.

### `config/objective_weights.json`

Defines the transparent multi-objective weights.

### `config/simulation_config.json`

Defines prerequisite paths, timezone, time resolution and detection thresholds. Relative prerequisite paths are interpreted from the Phase 11 project root.

## Validation

Validation checks include:

- required input schema
- timestamps and timezone handling
- duplicate decision points
- exact scenario alignment
- non-negative PV generation
- sequential battery SOC bounds
- battery energy consistency
- charge/discharge efficiency
- inverter apparent power
- reactive capability
- voltage recalculation
- hard constraint status
- objective normalization
- selected candidate feasibility
- explanation/output consistency

Serious input errors raise exceptions instead of being silently repaired.

## Tests

Tests are offline and include numerical assertions for:

- input loading
- condition detection
- candidate generation
- battery charge/discharge equations
- inverter Q capability
- voltage recalculation
- hard voltage rejection
- objective normalization
- sequential scenario execution
- duplicate output validation
- deterministic random seed behavior

Run:

```powershell
python -m pytest -q
```

## Windows execution

From the SolarGrid repository:

```powershell
cd "C:\Users\HARAPRIYA\Downloads\SolarForecast"
cd .\phase_11_grid_action_simulation
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.main
```

Inspect outputs:

```powershell
Get-ChildItem .\data\output -File | Select-Object Name, Length
Get-ChildItem .\visualizations -File | Select-Object Name, Length
Import-Csv .\data\output\detected_operating_conditions.csv | Select-Object -First 5 | Format-Table
Import-Csv .\data\output\candidate_action_evaluations.csv | Select-Object -First 5 | Format-Table
Import-Csv .\data\output\selected_grid_actions.csv | Select-Object -First 5 | Format-Table
Import-Csv .\data\output\battery_soc_timeseries.csv | Select-Object -First 5 | Format-Table
Get-Content .\data\output\decision_engine_validation.json
```

## Scientific and operational limitations

This engine performs offline scenario-based decision support.

It does not:

- communicate with physical grid infrastructure
- control real batteries or inverters
- read real feeder voltage telemetry
- guarantee voltage compliance
- prove real-world grid stability improvement
- estimate validated economic savings
- provide a utility-approved dispatch strategy
- establish real Bhubaneswar feeder topology
- establish actual battery installation records
- establish actual inverter reactive-power capability

The five feeders are simulated zones. Phase 10's electrical model is an assumption-driven screening model, not a full OpenDSS/GridLAB-D utility power-flow study.

The cloud events and rapid fluctuations originate from Phase 09's synthetic cloud-transient stress-test model. They are not measured cloud movement or measured inverter generation.

The candidate action selected by this engine is the best-scoring feasible candidate among the configured finite simulated actions. It is not a guaranteed globally optimal or field-validated control decision.

## Reproducibility

No internet connection is required. Configuration is file-based and candidate generation is deterministic. The configured random seed is recorded in `simulation_run_metadata.json`; Phase 11 itself does not introduce random action selection.

## Phase boundary

This package implements **Phase 11 only**. It does not modify or overwrite Phases 01–10 and does not implement Phase 12 or a frontend integration.
