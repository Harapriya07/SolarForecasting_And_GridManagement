from __future__ import annotations
from .data_loader import load_historical
from .pv_physical_model import add_scenario_forecasts
from .utils import load_config, resolve_path

def generate_historical_scenarios(output_path=None):
    cfg = load_config()
    weather = load_historical()
    weather["location"] = cfg["project"]["location"]
    weather["location_query_point"] = "20.30126,85.81658 (representative point; not cluster-specific)"
    result = add_scenario_forecasts(weather, cfg, method="simplified_physics_informed_pv_baseline_historical_scenario")
    out = output_path or resolve_path("data/predictions/historical_2024_generation_scenarios.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(out, index=False)
    return result, out

if __name__ == "__main__":
    frame, path = generate_historical_scenarios()
    print(f"Generated {len(frame)} historical scenario rows: {path}")
