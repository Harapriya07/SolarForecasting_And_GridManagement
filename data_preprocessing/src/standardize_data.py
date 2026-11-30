from __future__ import annotations
from pathlib import Path
import pandas as pd

CANONICAL = ['ghi_w_m2','dhi_w_m2','dni_w_m2','temperature_c','relative_humidity_pct','cloud_cover_pct','wind_speed_ms','precipitation_mm']


def _source_settings(path: Path, cfg: dict) -> dict:
    stem = path.stem.lower()
    for name, settings in cfg.get('datasets', {}).items():
        if settings.get('filename_contains', name).lower() in stem: return settings
    return {}


def standardize_frame(df: pd.DataFrame, path: Path, cfg: dict) -> tuple[pd.DataFrame, dict]:
    settings = _source_settings(path, cfg)
    aliases = cfg.get('column_aliases', {})
    lookup = {str(c).strip().lower(): c for c in df.columns}
    mapped = {}
    for canonical, names in aliases.items():
        for name in names:
            if name.lower() in lookup:
                mapped[canonical] = lookup[name.lower()]; break
    if 'timestamp' not in mapped:
        # NASA POWER tabular date components are supported explicitly.
        parts = {k: lookup.get(k.lower()) for k in ('YEAR','MO','DY','HR')}
        if all(parts.values()):
            df = df.copy()
            df['__timestamp'] = pd.to_datetime(dict(year=pd.to_numeric(df[parts['YEAR']], errors='coerce'),
                month=pd.to_numeric(df[parts['MO']], errors='coerce'), day=pd.to_numeric(df[parts['DY']], errors='coerce'),
                hour=pd.to_numeric(df[parts['HR']], errors='coerce')), errors='coerce')
            mapped['timestamp'] = '__timestamp'
    if 'timestamp' not in mapped: raise ValueError('No recognized timestamp column; source schema requires explicit mapping')
    out = pd.DataFrame({'timestamp_source': df[mapped['timestamp']]})
    parsed = pd.to_datetime(out['timestamp_source'], errors='coerce')
    tz_name = settings.get('timestamp_timezone') or cfg['project'].get('source_timezone')
    if parsed.dt.tz is None:
        if not tz_name: raise ValueError('Naive timestamps have no verified source timezone; configure it explicitly')
        parsed = parsed.dt.tz_localize(tz_name, ambiguous='NaT', nonexistent='NaT')
    out['timestamp_utc'] = parsed.dt.tz_convert('UTC')
    out['timestamp_local'] = out['timestamp_utc'].dt.tz_convert(cfg['project'].get('reporting_timezone','Asia/Kolkata'))
    units = settings.get('units', {})
    unit_notes = {}
    for canonical in CANONICAL:
        if canonical not in mapped: continue
        unit = units.get(canonical)
        if not unit: continue
        values = pd.to_numeric(df[mapped[canonical]], errors='coerce')
        if canonical == 'temperature_c' and unit in {'K','kelvin'}: values = values - 273.15
        elif canonical == 'wind_speed_ms' and unit in {'km/h','kmh'}: values = values / 3.6
        elif canonical in {'ghi_w_m2','dhi_w_m2','dni_w_m2'} and unit in {'kW/m2','kW m-2'}: values = values * 1000
        elif canonical == 'ghi_w_m2' and unit == 'Wh/m2_hourly_mean_equivalent':
            # NASA POWER documents hourly shortwave values as Wh/m² over the hour.
            # Dividing hourly energy by a 1-hour interval yields the interval-mean W/m².
            values = values / 1.0
        elif canonical == 'precipitation_mm' and unit in {'m','metre','meter'}: values = values * 1000
        elif canonical == 'relative_humidity_pct' and unit in {'fraction','0-1','Wh/m2_hourly_mean_equivalent','mm/hour'}: values = values * 100
        elif unit not in {'W/m2','C','percent','m/s','mm','K','kelvin','km/h','kmh','kW/m2','kW m-2','m','metre','meter','fraction','0-1','Wh/m2_hourly_mean_equivalent','mm/hour'}:
            raise ValueError(f'Unsupported/unverified unit {unit!r} for {canonical}')
        out[canonical] = values
        unit_notes[canonical] = {'source_unit': unit, 'conversion_note': ('NASA hourly Wh/m² divided by 1-hour interval; numeric value is interval-mean W/m²' if unit == 'Wh/m2_hourly_mean_equivalent' else ('hourly accumulation retained as mm per hour' if unit == 'mm/hour' else 'no numeric conversion required')), 'standard_unit': {'ghi_w_m2':'W/m²','dhi_w_m2':'W/m²','dni_w_m2':'W/m²','temperature_c':'°C','relative_humidity_pct':'%','cloud_cover_pct':'%','wind_speed_ms':'m/s','precipitation_mm':'mm'}[canonical]}
    out['source_file'] = path.name
    out['data_classification'] = settings.get('classification','unverified_source_classification')
    out['source_row_number'] = range(2, len(out)+2)
    return out, {'source': path.name, 'mapped_columns': mapped, 'unit_conversions': unit_notes,
                 'timestamp_timezone_assumption': tz_name, 'classification': out['data_classification'].iloc[0] if len(out) else None}
