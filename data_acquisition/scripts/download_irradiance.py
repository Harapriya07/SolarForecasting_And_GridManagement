from __future__ import annotations

import argparse
from pathlib import Path

from scripts.common import PACKAGE_ROOT, get_logger, load_config, get_csv, save_download

def download_nwic(include_forward_resource: bool = False, force: bool = False) -> list[Path]:
    config = load_config()
    sources = config["sources"]
    keys = ["nwic_odisha_telemetry_2021_2025"]
    if include_forward_resource:
        keys.append("nwic_odisha_telemetry_2026_2030")
    saved: list[Path] = []

    for key in keys:
        source = sources[key]
        url = source["download_url"]
        filename = url.rsplit("/", 1)[-1].split("?", 1)[0]
        destination = PACKAGE_ROOT / "data" / "raw" / "irradiance" / filename
        if destination.exists() and not force:
            get_logger().info("Skipping existing raw file: %s", destination)
            saved.append(destination)
            continue
        try:
            response = get_csv(url)
            path = save_download(
                response, destination, provider=source["provider"],
                classification=source["classification"], query_parameters={},
                force=force,
                notes="Provider describes hourly Odisha solar-radiation telemetry. Exact field meaning, units, stations and coverage must be inspected from this raw CSV.",
            )
            saved.append(path)
        except Exception as exc:
            get_logger().exception("NWIC resource unavailable: %s", exc)
            raise
    return saved

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--include-forward-resource", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for item in download_nwic(args.include_forward_resource, args.force):
        print(item)
