from .forecast_generator import generate_forecast

def main():
    result, path = generate_forecast()
    print(f"Generated {len(result)} scenario rows: {path}")
if __name__ == "__main__": main()
