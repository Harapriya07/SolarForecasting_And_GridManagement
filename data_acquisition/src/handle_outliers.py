from __future__ import annotations
import pandas as pd


def flag_outliers(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    out = df.copy(); report = {}
    ranges = cfg.get('quality',{}).get('physical_ranges',{})
    for col, (low, high) in ranges.items():
        if col not in out: continue
        x = pd.to_numeric(out[col], errors='coerce')
        invalid = x.notna() & ((x < low) | (x > high))
        out[f'{col}_physical_range_flag'] = invalid
        # Impossible/invalid values become null, with original value preserved in a companion column.
        out.loc[invalid, f'{col}_original_invalid'] = x[invalid]
        out.loc[invalid, col] = pd.NA
        q1, q3 = x.quantile(.25), x.quantile(.75)
        iqr = q3-q1
        mult = cfg.get('quality',{}).get('outlier_iqr_multiplier',3.0)
        statistical = x.notna() & ((x < q1-mult*iqr) | (x > q3+mult*iqr)) if pd.notna(iqr) else pd.Series(False,index=x.index)
        out[f'{col}_statistical_outlier_flag'] = statistical
        report[col] = {'physical_range_violations': int(invalid.sum()), 'statistical_outliers_flagged_not_removed': int(statistical.sum()), 'accepted_range': [low,high]}
    return out, report
