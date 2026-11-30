import numpy as np
import pytest
from src.pv_physical_model import estimate_pv_power

def test_zero_irradiance_produces_zero_power():
    assert estimate_pv_power([0], [30], 5)[0] == 0

def test_power_is_nonnegative_and_capped_by_capacity():
    result = estimate_pv_power([0, 500, 1000, 1500], [25, 25, 25, 25], 5)
    assert np.all(result >= 0)
    assert np.all(result <= 5)

def test_higher_capacity_scales_output():
    low = estimate_pv_power([800], [25], 1)[0]
    high = estimate_pv_power([800], [25], 5)[0]
    assert high == pytest.approx(low * 5)

def test_hotter_cell_reduces_power():
    mild = estimate_pv_power([800], [25], 5)[0]
    hot = estimate_pv_power([800], [40], 5)[0]
    assert hot < mild

def test_invalid_capacity_rejected():
    with pytest.raises(ValueError):
        estimate_pv_power([500], [25], 0)
