from __future__ import annotations
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

VARS = {'ghi_w_m2':'Solar irradiance (W/m²)','dhi_w_m2':'Diffuse irradiance (W/m²)','dni_w_m2':'Direct normal irradiance (W/m²)',
        'temperature_c':'Temperature (°C)','relative_humidity_pct':'Relative humidity (%)','cloud_cover_pct':'Cloud cover (%)',
        'wind_speed_ms':'Wind speed (m/s)','precipitation_mm':'Precipitation (mm)'}


def run_eda(df: pd.DataFrame, viz_dir: Path, name_prefix: str = "") -> dict:
    result = {'rows': len(df), 'plots_created': [], 'variables_found': []}
    prefix = (''.join(ch if ch.isalnum() or ch in '-_' else '_' for ch in name_prefix) + '_') if name_prefix else ''
    if df.empty:
        return result
    folders = {'distributions':viz_dir/'distributions','correlations':viz_dir/'correlations','temporal_analysis':viz_dir/'temporal_analysis'}
    for folder in folders.values(): folder.mkdir(parents=True, exist_ok=True)
    cols = [c for c in df.columns if any(c == v or c.startswith(v+'__') for v in VARS)]
    result['variables_found'] = cols
    for col in cols:
        label = next((v for k,v in VARS.items() if col == k or col.startswith(k+'__')), col)
        s = pd.to_numeric(df[col], errors='coerce').dropna()
        if s.empty: continue
        fig, ax = plt.subplots(figsize=(8,4)); ax.hist(s, bins='auto', alpha=0.8, density=False)
        ax.set(title=f'{label} distribution — {col}', xlabel=label, ylabel='Frequency')
        fig.tight_layout(); path=folders['distributions']/f'{prefix}{col}_distribution.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
        if 'timestamp_utc' in df:
            tmp=df[['timestamp_utc',col]].copy(); tmp[col]=pd.to_numeric(tmp[col],errors='coerce'); tmp['hour_local']=tmp.timestamp_utc.dt.tz_convert('Asia/Kolkata').dt.hour
            hourly=tmp.groupby('hour_local')[col].mean().dropna()
            if not hourly.empty:
                fig,ax=plt.subplots(figsize=(8,4)); hourly.plot(ax=ax,marker='o')
                ax.set(title=f'{label} by local hour — {col}',xlabel='Hour of day (Asia/Kolkata)',ylabel=label); fig.tight_layout()
                path=folders['temporal_analysis']/f'{prefix}{col}_hourly_profile.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
            tmp['date_local'] = tmp['timestamp_utc'].dt.tz_convert('Asia/Kolkata').dt.date
            daily = tmp.groupby('date_local')[col].mean().dropna()
            if not daily.empty:
                fig,ax=plt.subplots(figsize=(10,4)); daily.plot(ax=ax)
                ax.set(title=f'Daily mean {label} — {col}',xlabel='Date (Asia/Kolkata)',ylabel=label); fig.autofmt_xdate(); fig.tight_layout()
                path=folders['temporal_analysis']/f'{prefix}{col}_daily_pattern.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
            tmp['month_local'] = tmp['timestamp_utc'].dt.tz_convert('Asia/Kolkata').dt.month
            monthly = tmp.groupby('month_local')[col].mean().dropna()
            if not monthly.empty:
                fig,ax=plt.subplots(figsize=(8,4)); monthly.plot(ax=ax,marker='o')
                ax.set(title=f'Monthly mean {label} — {col}',xlabel='Month (Asia/Kolkata calendar)',ylabel=label); fig.tight_layout()
                path=folders['temporal_analysis']/f'{prefix}{col}_monthly_pattern.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
    # Missingness is shown for the variables present; this does not imply that absent variables were measured.
    if cols:
        missing = df[cols].isna().mean().mul(100).sort_values(ascending=False)
        fig,ax=plt.subplots(figsize=(max(7,len(cols)*.8),4)); missing.plot(kind='bar',ax=ax)
        ax.set(title='Missing data by available variable',xlabel='Source variable',ylabel='Missing values (%)'); fig.tight_layout()
        path=folders['temporal_analysis']/f'{prefix}missingness_by_variable.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
    correlation_candidates=['ghi_w_m2','dhi_w_m2','dni_w_m2','temperature_c','relative_humidity_pct','cloud_cover_pct','wind_speed_ms','precipitation_mm']
    numeric=df[[c for c in correlation_candidates if c in df.columns]].apply(pd.to_numeric,errors='coerce')
    if numeric.shape[1] >= 2:
        fig,ax=plt.subplots(figsize=(max(7,numeric.shape[1]*.7),6)); sns.heatmap(numeric.corr(),cmap='vlag',center=0,ax=ax)
        ax.set_title('Correlation matrix (available numeric variables)'); fig.tight_layout()
        path=folders['correlations']/f'{prefix}correlation_matrix.png'; fig.savefig(path,dpi=140); plt.close(fig); result['plots_created'].append(str(path))
    return result
