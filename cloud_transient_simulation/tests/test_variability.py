import pandas as pd
import numpy as np
from src.variability import _metrics

def test_timestamp_aware_ramp():
    ts=pd.to_datetime(["2025-01-01 00:00","2025-01-01 00:05","2025-01-01 00:15"]).tz_localize("Asia/Kolkata")
    g=pd.DataFrame({"timestamp":ts,"generation_kw":[0,5,10],"net_kw":[0,5,15],"status":["BALANCED","EXPORT","EXPORT"]})
    m=_metrics(g,"generation_kw","net_kw","status")
    assert np.isclose(m["max_abs_ramp_rate_kw_per_hour"],60)
    assert np.isclose(m["max_abs_five_min_net_injection_change_kw"],10)
