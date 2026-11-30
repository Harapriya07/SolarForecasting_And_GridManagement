from __future__ import annotations
import json
from pathlib import Path
import pandas as pd


def discover_files(input_dir: Path) -> list[Path]:
    if not input_dir.exists(): return []
    return sorted(p for p in input_dir.rglob('*') if p.is_file() and p.suffix.lower() in {'.csv', '.json'} and 'metadata' not in {part.lower() for part in p.relative_to(input_dir).parts[:-1]})


def load_source(path: Path) -> pd.DataFrame:
    """Load supported tabular CSV or Open-Meteo-style hourly JSON without changing source files."""
    if path.suffix.lower() == '.csv':
        # NASA POWER CSVs may contain metadata preamble lines. Locate their tabular header
        # without using pandas' comment character (which could discard negative/date values).
        lines = path.read_text(encoding='utf-8-sig', errors='replace').splitlines()
        header_idx = next((i for i, line in enumerate(lines)
                           if all(token in [part.strip().upper() for part in line.split(',')]
                                  for token in ('YEAR','MO','DY','HR'))), None)
        if header_idx is not None:
            return pd.read_csv(path, skiprows=header_idx, low_memory=False)
        return pd.read_csv(path, low_memory=False)
    payload = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(payload, dict) and isinstance(payload.get('hourly'), dict):
        return pd.DataFrame(payload['hourly'])
    if isinstance(payload, list): return pd.DataFrame(payload)
    if isinstance(payload, dict) and isinstance(payload.get('data'), list): return pd.DataFrame(payload['data'])
    raise ValueError(f"Unsupported JSON structure in {path.name}; expected hourly object or records list")


def profile_frame(df: pd.DataFrame, path: Path) -> dict:
    profile = {
        'filename': path.name, 'path': str(path), 'rows': int(len(df)), 'columns_count': int(len(df.columns)),
        'columns': [{'name': str(c), 'dtype': str(df[c].dtype), 'missing_count': int(df[c].isna().sum()),
                     'missing_pct': round(float(df[c].isna().mean() * 100), 4),
                     'unique_values': int(df[c].nunique(dropna=True))} for c in df.columns],
        'exact_duplicate_rows': int(df.duplicated().sum()),
    }
    for candidate in ('time', 'timestamp', 'datetime', 'valid_time'):
        if candidate in df.columns:
            ts = pd.to_datetime(df[candidate], errors='coerce')
            profile['timestamp_column'] = candidate
            profile['timestamp_parse_failures'] = int(ts.isna().sum())
            if ts.notna().any():
                profile['date_start'] = str(ts.min()); profile['date_end'] = str(ts.max())
                profile['distinct_timestamps'] = int(ts.nunique())
            break
    return profile
