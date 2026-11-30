import pandas as pd

def generate_consumption_profiles(timestamps, config):
    settings = config["consumption"]
    base_loads = settings["base_load_kw"]
    multipliers = {int(k): float(v) for k, v in settings["hourly_multipliers"].items()}
    ts = pd.Series(pd.to_datetime(timestamps, utc=True).drop_duplicates().sort_values())
    records = []
    for timestamp in ts:
        hour_factor = multipliers[int(timestamp.hour)]
        day_factor = float(
            settings["weekend_multiplier"] if timestamp.dayofweek >= 5
            else settings["weekday_multiplier"]
        )
        for scenario, base_kw in base_loads.items():
            records.append({
                "timestamp": timestamp,
                "consumption_scenario": scenario.upper(),
                "local_consumption_kw": float(base_kw) * hour_factor * day_factor,
                "consumption_data_type": settings["data_type"],
                "consumption_profile_name": settings["profile_name"],
            })
    return pd.DataFrame(records)
