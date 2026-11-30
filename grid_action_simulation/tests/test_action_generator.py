import pandas as pd
from src.action_generator import generate_actions

def test_generator_has_no_action_and_controls():
    cfg={"action":{"curtailment_levels_pct":[0,10],"battery_charge_levels_kw":[0,2],"battery_discharge_levels_kw":[0,2],"reactive_support_levels_kvar":[0,5],"enable_combined_actions":True,"combined_action_pairs":[["BATTERY_CHARGING","REACTIVE_POWER_SUPPORT"]]},"battery":{"enabled":True}}
    acts=generate_actions(pd.Series({"operating_condition_flags":"HIGH_VOLTAGE_RISK|HIGH_SOLAR_EXPORT"}),cfg)
    types={a.action_type for a in acts}
    assert {"NO_INTERVENTION","ACTIVE_POWER_CURTAILMENT","BATTERY_CHARGING","REACTIVE_POWER_SUPPORT","COMBINED"} <= types
    assert "BATTERY_DISCHARGING" not in types
