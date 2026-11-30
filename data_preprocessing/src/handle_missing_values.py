from __future__ import annotations
import pandas as pd


def missingness_report(df: pd.DataFrame) -> dict:
    return {c: {'count': int(df[c].isna().sum()), 'pct': round(float(df[c].isna().mean()*100), 4)} for c in df.columns}


def treat_missing(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    # Conservative policy: retain nulls; no interpolation/imputation without source-specific justification.
    out = df.copy()
    return out, {'method': 'no_imputation', 'nulls_preserved': int(out.isna().sum().sum()), 'reason': 'Avoid fabricated weather/irradiance values and unsupported long-gap interpolation.'}
