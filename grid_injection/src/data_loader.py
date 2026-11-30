from pathlib import Path
import pandas as pd
from .utils import project_root

def load_forecast(path=None):
    source = Path(path) if path else project_root() / "data" / "input" / "solar_generation_forecast_24h.csv"
    if not source.exists():
        raise FileNotFoundError(
            f"Phase 03 forecast not found: {source}. Copy "
            "'solar_generation_forecast_24h.csv' into phase_04_grid_injection/data/input/."
        )
    return pd.read_csv(source)
