from __future__ import annotations
import pandas as pd


def align_frames(frames: list[tuple[str, pd.DataFrame]]) -> tuple[pd.DataFrame, dict]:
    """Outer-align source tables on UTC instants; retain source-specific columns and missingness."""
    if not frames: return pd.DataFrame(columns=['timestamp_utc']), {'sources': [], 'overlap_start': None, 'overlap_end': None, 'alignment': 'none'}
    merged = None; ranges = []
    for name, frame in frames:
        if frame.empty: continue
        ranges.append((frame['timestamp_utc'].min(), frame['timestamp_utc'].max()))
        keep = ['timestamp_utc'] + [c for c in frame.columns if c in {'timestamp_local','data_classification'} or c in {
            'ghi_w_m2','dhi_w_m2','dni_w_m2','temperature_c','relative_humidity_pct','cloud_cover_pct','wind_speed_ms','precipitation_mm'}]
        part = frame[keep].copy()
        rename = {c: f'{c}__{name}' for c in part.columns if c not in {'timestamp_utc','timestamp_local'}}
        part = part.rename(columns=rename)
        merged = part if merged is None else merged.merge(part, on='timestamp_utc', how='outer', validate='one_to_one')
    if merged is None: merged = pd.DataFrame(columns=['timestamp_utc'])
    merged = merged.sort_values('timestamp_utc').reset_index(drop=True)
    overlap_start = max(r[0] for r in ranges) if ranges else None
    overlap_end = min(r[1] for r in ranges) if ranges else None
    exact_common = None
    if len([f for _,f in frames if not f.empty]) >= 2:
        indexes = [pd.Index(f['timestamp_utc'].dropna().unique()) for _,f in frames if not f.empty]
        exact_common = indexes[0]
        for idx in indexes[1:]: exact_common = exact_common.intersection(idx)
    else:
        exact_common = pd.Index([])
    return merged, {'sources': [n for n,_ in frames], 'coverage_overlap_start': overlap_start, 'coverage_overlap_end': overlap_end,
                    'overlap_exists': bool(ranges and overlap_start <= overlap_end),
                    'exact_common_timestamp_count': int(len(exact_common)),
                    'exact_timestamp_overlap': bool(len(exact_common) > 0),
                    'alignment': 'outer join on exact UTC timestamp; no interpolation or forced resampling',
                    'rows': len(merged)}
