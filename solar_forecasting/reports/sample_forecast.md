# Sample Forecast Output

`data/predictions/historical_2024_generation_scenarios.csv` contains a historical-input demonstration of the physics-informed model for all 8,784 hourly Open-Meteo archive records and three hypothetical capacity scenarios (26,352 rows total).

This is intentionally labelled a historical scenario run, not a future forecast. It is included to verify the full data-to-power pipeline while a fresh Open-Meteo forecast must be retrieved before live 24-hour prediction. See `historical_scenario_summary.csv` and the plots in `visualizations/`.
