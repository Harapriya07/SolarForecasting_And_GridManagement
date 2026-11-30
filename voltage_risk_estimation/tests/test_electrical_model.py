import math
import pytest
from src.electrical_model import reactive_from_pf, segment_voltage_drop_v

def test_voltage_drop_known_case():
    assert segment_voltage_drop_v(1.0,0.0,10.0,0.0,1000.0) == pytest.approx(10.0)

def test_reactive_power_pf():
    assert reactive_from_pf(10,0.8) == pytest.approx(7.5)

def test_unity_pf():
    assert reactive_from_pf(10,1.0) == pytest.approx(0.0)

def test_export_sign_reverses_resistive_drop():
    assert segment_voltage_drop_v(1.0,0.0,-10.0,0.0,1000.0) == pytest.approx(-10.0)
