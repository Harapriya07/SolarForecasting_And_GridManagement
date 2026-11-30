from src.risk_classifier import classify_pu
from src.config import VoltageThresholds
T=VoltageThresholds(.97,1.03,.95,1.05,.90,1.10)
def test_normal(): assert classify_pu(1.0,T)=='NORMAL'
def test_low_warning(): assert classify_pu(.96,T)=='LOW_VOLTAGE_WARNING'
def test_low_critical(): assert classify_pu(.89,T)=='LOW_VOLTAGE_CRITICAL'
def test_high_warning(): assert classify_pu(1.04,T)=='HIGH_VOLTAGE_WARNING'
def test_high_critical(): assert classify_pu(1.11,T)=='HIGH_VOLTAGE_CRITICAL'
