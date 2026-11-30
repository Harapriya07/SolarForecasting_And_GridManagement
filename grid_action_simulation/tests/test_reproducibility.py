import numpy as np

def test_seed_reproducibility():
    a=np.random.default_rng(20261130).normal(size=5); b=np.random.default_rng(20261130).normal(size=5)
    assert np.array_equal(a,b)
