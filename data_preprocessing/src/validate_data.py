from __future__ import annotations
import pandas as pd


def validate_frame(df: pd.DataFrame, cfg: dict) -> dict:
    result = {'rows': int(len(df)), 'null_timestamps': int(df['timestamp_utc'].isna().sum()) if 'timestamp_utc' in df else len(df),
              'duplicate_timestamps': int(df['timestamp_utc'].duplicated(keep=False).sum()) if 'timestamp_utc' in df else None,
              'non_monotonic': bool(not df['timestamp_utc'].dropna().is_monotonic_increasing) if 'timestamp_utc' in df else None,
              'sampling': {}, 'variables': {}}
    if 'timestamp_utc' in df:
        deltas = df['timestamp_utc'].dropna().sort_values().diff().dropna()
        if not deltas.empty:
            counts = deltas.value_counts()
            result['sampling'] = {'median_interval': str(deltas.median()), 'minimum_interval': str(deltas.min()),
                                  'maximum_interval': str(deltas.max()), 'irregular_intervals': int((deltas != counts.index[0]).sum()),
                                  'most_common_interval': str(counts.index[0])}
    for col, bounds in cfg.get('quality',{}).get('physical_ranges',{}).items():
        if col in df:
            x = pd.to_numeric(df[col], errors='coerce')
            result['variables'][col] = {'missing': int(x.isna().sum()), 'below_range': int((x < bounds[0]).sum()),
                'above_range': int((x > bounds[1]).sum()), 'min': x.min(), 'max': x.max()}
    return result
