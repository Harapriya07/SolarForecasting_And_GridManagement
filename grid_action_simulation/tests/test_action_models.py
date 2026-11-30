import math
from src.action_models import battery_soc_next, inverter_q_limit

def test_battery_charge_soc():
    assert math.isclose(battery_soc_next(0.5, 2, 0.5, 10, 0.9, 0.9), 0.59)

def test_battery_discharge_efficiency():
    assert math.isclose(battery_soc_next(0.5, -2, 0.5, 10, 0.9, 0.8), 0.375)

def test_inverter_q_limit():
    q=inverter_q_limit(12,15,0.95)
    assert q > 0 and q <= math.sqrt(15**2-12**2)+1e-9
