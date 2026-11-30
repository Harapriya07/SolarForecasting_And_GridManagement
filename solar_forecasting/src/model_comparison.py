from __future__ import annotations
import pandas as pd
from .data_loader import load_historical, load_nasa_comparison
from .utils import resolve_path

def compare_sources(output_path=None):
    om = load_historical()[["timestamp_utc", "ghi_w_m2"]].rename(columns={"ghi_w_m2": "open_meteo_ghi_w_m2"})
    nasa = load_nasa_comparison()[["timestamp_utc", "ghi_w_m2"]].rename(columns={"ghi_w_m2": "nasa_power_ghi_w_m2"})
    # No merge: the UTC grids differ by 30 minutes and have no exact common instants.
    stats = []
    for name, df, col in [("Open-Meteo archive", om, "open_meteo_ghi_w_m2"), ("NASA POWER", nasa, "nasa_power_ghi_w_m2")]:
        stats.append({"source": name, "rows": len(df), "start_utc": df.timestamp_utc.min().isoformat(), "end_utc": df.timestamp_utc.max().isoformat(), "ghi_mean_w_m2": df[col].mean(), "ghi_median_w_m2": df[col].median(), "ghi_p95_w_m2": df[col].quantile(.95), "ghi_max_w_m2": df[col].max()})
    report = pd.DataFrame(stats)
    out = output_path or resolve_path("reports/source_comparison.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(out, index=False)
    return report

if __name__ == "__main__":
    result = compare_sources()
    print(result.to_string(index=False))
