from .consumption_profiles import generate_consumption_profiles
from .injection_calculator import calculate_injection

def generate_scenarios(forecast, config):
    profiles = generate_consumption_profiles(forecast["timestamp"], config)
    tolerance = float(config["classification"].get("tolerance_kw", 1e-6))
    estimates = calculate_injection(forecast, profiles, tolerance)
    return profiles, estimates
