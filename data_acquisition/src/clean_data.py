from __future__ import annotations
import pandas as pd


def clean_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    out = df.copy()
    before = len(out)
    exact_dup = out.duplicated(subset=['timestamp_utc'] + [c for c in out.columns if c not in {'timestamp_source','timestamp_local','timestamp_utc','source_row_number'}], keep='first')
    out = out.loc[~exact_dup].copy()
    # Conflicting rows at the same instant are not arbitrarily selected; exclude them from the modeling-ready table.
    conflict_mask = out['timestamp_utc'].duplicated(keep=False)
    conflicts = int(conflict_mask.sum())
    out = out.loc[~conflict_mask].copy()
    bad_ts = int(out['timestamp_utc'].isna().sum())
    out = out.loc[out['timestamp_utc'].notna()].copy()
    out = out.sort_values('timestamp_utc', kind='stable').reset_index(drop=True)
    return out, {'input_rows': before, 'exact_duplicate_rows_removed': int(exact_dup.sum()),
                 'conflicting_duplicate_timestamp_rows_excluded': conflicts, 'rows_with_invalid_timestamp_removed': bad_ts,
                 'output_rows': len(out), 'policy': 'Exact duplicates removed; conflicting timestamp rows excluded rather than selecting an arbitrary value.'}
