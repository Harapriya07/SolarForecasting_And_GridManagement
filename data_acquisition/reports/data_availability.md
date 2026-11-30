# Data Availability Assessment

**As of:** 28 November 2026

## 1. Summary matrix

| Required data | Bhubaneswar availability status | Phase 01 decision |
|---|---|---|
| Historical GHI | Available as gridded/reanalysis estimates through NASA POWER and Open-Meteo; regional Odisha telemetry CSV advertised but not yet inspected | Acquire NASA POWER + Open-Meteo; attempt NWIC |
| Historical DNI/DHI | Available in Open-Meteo historical weather variable catalogue; gridded/reanalysis-derived | Acquire via Open-Meteo; verify values/coverage |
| Future irradiance/weather | Available through Open-Meteo forecast model API; forecast, not observed | Acquire for current 24-hour forecast workflow |
| Historical weather observations | IMD station data may be requestable; station and access confirmation needed | Optional manual request; no verified open Bhubaneswar hourly station extract yet |
| Historical weather reanalysis | NASA POWER and Open-Meteo | Acquire |
| Odisha solar radiation telemetry | NWIC portal lists 2021–2025 and 2026–2030 hourly CSV resources | High priority attempt; actual station metadata and units unknown |
| Rooftop PV installation/capacity | OERC tariff order contains TPCODL-wide rooftop solar aggregates | Context only; no five-cluster capacity inventory |
| Hourly rooftop PV generation | No openly accessible cluster-level measured dataset verified | Not available for current prototype unless utility/customer data is supplied |
| Local hourly consumption/load | No openly accessible five-cluster hourly load series verified | Use synthetic/scenario profiles later, explicitly labelled |
| Net-metered export | No public interval-level cluster export dataset verified | Do not claim actual export |
| Feeder voltage/loading/reverse flow | TPCODL GIS applications exist but key network tools are employee/configured-access; no open measurement feed verified | Do not claim actual feeder condition or grid injection |

## 2. Rooftop solar data

The OERC FY 2026–27 tariff order contains TPCODL-reported rooftop solar deployment figures. These are aggregated at the distribution-licensee level. They do not identify installations within Patia, Chandrasekharpur, Nayapalli, Khandagiri or Saheed Nagar. They also do not provide hourly generation/export series.

Therefore:
- Do not divide TPCODL installed capacity by five.
- Do not infer neighbourhood capacity from population, building counts or state-wide scheme counts.
- Do not use these totals as supervised hourly training labels.
- If cluster capacities are needed for Phase 03, keep them as explicit scenario assumptions until TPCODL, OREDA or another authoritative source supplies geographically attributable capacity.

## 3. Consumption and injection

No measured hourly consumption series for the five pilot clusters was identified in the reviewed public sources. No interval net-metered export dataset was identified either.

The project can still calculate **scenario-based estimated export** later:

`estimated_export_kWh = max(0, modelled_generation_kWh - scenario_consumption_kWh)`

If battery charging, curtailment or additional losses are not represented, they must not be subtracted. Scenario profiles must be named and visibly labelled synthetic. Generation and export remain separate quantities.

## 4. Feeder/network measurements

TPCODL has internal GIS and feeder-energy-audit applications. Public portal descriptions indicate employee/configured access for network applications. The existence of a GIS portal is not evidence that live feeder measurements are public or downloadable.

Until authorized data is obtained, the prototype cannot state:
- actual feeder voltage or voltage rise;
- actual reverse power flow;
- transformer loading or thermal constraints;
- feeder-level export/injection;
- live grid conditions;
- automatic grid control.

## 5. What can be built with available weather/irradiance

The verified API documentation supports a physically informed, hourly PV generation estimate using irradiance, temperature, configured capacity and a performance ratio. It is a model estimate, not measured cluster output.

The prototype can:
1. retrieve weather/irradiance model inputs;
2. estimate hourly PV generation under documented capacity/PR assumptions;
3. show city-pilot and cluster scenario results;
4. apply low/typical/high synthetic consumption profiles;
5. estimate scenario-based export;
6. compute hourly variability of that estimated export;
7. generate advisory recommendations tied to explicit thresholds;
8. disclose provenance and uncertainty limitations.

## 6. Required data request if utility collaboration becomes possible

Request anonymized, interval-aligned data for a defined pilot period:
- cluster/feeder mapping or anonymized service-area mapping;
- rooftop PV installed AC/DC capacity and commissioning date;
- hourly inverter generation (kWh) or power (kW);
- hourly site load or net import/export meter registers;
- export/import direction and meter interval convention;
- feeder-level active/reactive power, voltage, current, transformer loading, if available;
- measurement timestamps/timezone, units, meter accuracy, missingness, calibration and data-use permission.

Do not request personally identifiable customer data. A feeder-to-cluster mapping must be supplied by the utility, not inferred.
