"""No supervised training is performed until genuine PV generation labels exist."""
def main():
    print("SKIPPED: no genuine historical rooftop PV generation labels or verified capacities were supplied.")
    print("No synthetic targets were created; no ML model was trained; no accuracy score is reported.")
if __name__ == "__main__": main()
