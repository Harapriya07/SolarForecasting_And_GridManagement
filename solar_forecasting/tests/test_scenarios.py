from src.data_loader import load_historical
from src.pv_physical_model import add_scenario_forecasts
from src.utils import load_config

def test_scenario_count_and_energy_units():
    weather = load_historical().head(4)
    result = add_scenario_forecasts(weather, load_config(), method="test")
    assert len(result) == 4 * 3
    assert set(result.capacity_scenario_kwp) == {1.0, 5.0, 10.0}
    assert (result.forecast_energy_kwh >= 0).all()
