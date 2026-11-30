# Data quality report

- Input forecast rows: 72
- Unique timestamps: 24
- PV capacity scenarios: 3
- Inferred interval: 1 hours
- Input column mapping: `{'timestamp': 'timestamp_utc', 'generation': 'forecast_generation_kw', 'capacity': 'capacity_scenario_kwp', 'capacity_scenario': 'capacity_scenario_type', 'retrieved_at': 'forecast_retrieved_at_utc', 'generation_method': 'model_method', 'weather_source': 'source'}`
- Input values were checked for invalid timestamps, missing generation, non-positive capacity, negative generation and duplicate timestamp/capacity pairs.
