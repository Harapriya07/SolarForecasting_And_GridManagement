from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd
from .utils import load_config, setup_logging, write_json
from .inspect_data import discover_files, load_source, profile_frame
from .data_profiling import write_profile_report
from .standardize_data import standardize_frame
from .validate_data import validate_frame
from .handle_missing_values import missingness_report, treat_missing
from .handle_outliers import flag_outliers
from .clean_data import clean_frame
from .align_datasets import align_frames
from .feature_engineering import add_time_features
from .eda import run_eda


def resolve(base: Path, value: str) -> Path:
    p=Path(value); return p if p.is_absolute() else (base/p).resolve()


def write_report(path: Path, title: str, body: list[str]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text('# '+title+'\n\n'+'\n'.join(body)+'\n',encoding='utf-8')


def run(config_path: Path) -> dict:
    cfg=load_config(config_path); root=config_path.parent.parent
    paths=cfg['paths']; input_dir=resolve(config_path.parent,paths['input_dir'])
    interim=resolve(config_path.parent,paths['interim_dir']); processed=resolve(config_path.parent,paths['processed_dir'])
    reports=resolve(config_path.parent,paths['reports_dir']); viz=resolve(config_path.parent,paths['visualizations_dir'])
    logs=resolve(config_path.parent,paths['logs_dir']); logger=setup_logging(logs)
    for p in [interim,processed,reports,viz,logs]: p.mkdir(parents=True,exist_ok=True)
    files=discover_files(input_dir); logger.info('Discovered %d supported input file(s) in %s',len(files),input_dir)
    profiles=[]; normalized=[]; source_meta=[]; quality=[]; cleaning=[]; outlier_reports=[]
    for path in files:
        try:
            raw=load_source(path); profiles.append(profile_frame(raw,path))
            norm,meta=standardize_frame(raw,path,cfg); meta['profile']=profiles[-1]
            val=validate_frame(norm,cfg); norm,miss=treat_missing(norm); norm,outliers=flag_outliers(norm,cfg); norm,clean=clean_frame(norm)
            source_key=path.stem.lower().replace(' ','_')
            norm.to_csv(interim/f'{source_key}_standardized.csv',index=False)
            normalized.append((source_key,norm)); source_meta.append(meta); quality.append({'source':path.name,'validation':val,'missingness':missingness_report(norm)})
            cleaning.append({'source':path.name,**clean,'missing_treatment':miss}); outlier_reports.append({'source':path.name,**outliers})
            logger.info('Processed %s: %d normalized rows',path.name,len(norm))
        except Exception as exc:
            logger.exception('Could not process %s',path.name)
            profiles.append({'filename':path.name,'load_error':str(exc)})
    write_profile_report(profiles,reports/'data_quality_report.md')
    if not normalized:
        msg=['## Acquisition status','',f'- Configured input path (relative to project layout): `{paths["input_dir"]}`','- Supported input files found: **0 successfully processed**.','- No measurements were generated, imputed, or fabricated.','- No processed forecast dataset was written.','', 'Place verified CSV/JSON source files in the configured Phase 01 raw-data directory, check source-specific timezone and units in `config/preprocessing_config.yaml`, then rerun.']
        write_report(reports/'eda_report.md','EDA Report — No Input Data',msg)
        write_report(reports/'preprocessing_report.md','Preprocessing Report — No Input Data',msg)
        write_report(reports/'data_dictionary.md','Data Dictionary — No Processed Dataset',['No final dataset exists because no acquired source dataset was available.'])
        write_report(reports/'data_quality_report.md','Data Quality Report — No Input Data',msg)
        summary={'status':'no_input_data','files_discovered':len(files),'files_processed':0,'processed_outputs':[],'message':'No acquired source dataset was available; no measurements fabricated.'}
        write_json(reports/'run_summary.json',summary); logger.warning('No usable source datasets; stopping without creating processed measurements.'); return summary
    write_report(reports/'data_quality_report.md','Data Quality Report', [
        f'- Successfully processed source files: {len(normalized)}',
        '- Per-file row/column/missingness profiles are recorded in `source_metadata.json`.',
        '- Physical-range violations are flagged and original invalid values are retained in companion columns.',
        '- Statistical IQR outliers are flagged only; they are not deleted.',
        '- Missing values are preserved; no interpolation or imputation is performed.',
        '- Conflicting duplicate timestamps and invalid timestamps are counted in the cleaning metadata.',
        '- Review source units/timezone and temporal continuity before using the output for model training.'
    ])
    aligned,align_meta=align_frames(normalized)
    aligned.to_csv(interim/'aligned_weather_irradiance.csv',index=False)
    featured=add_time_features(aligned,cfg)
    final_path=processed/'bhubaneswar_weather_irradiance_features.csv'
    featured.to_csv(final_path,index=False)
    eda=run_eda(featured,viz)
    write_report(reports/'eda_report.md','Exploratory Data Analysis',[
        f"- Rows in aligned table: {len(featured)}",f"- Available variables: {', '.join(eda['variables_found']) or 'None'}",
        f"- Plots created: {len(eda['plots_created'])}",'- EDA is descriptive of supplied source data only; no unsupported cluster-specific comparison is made.',
        '- See `data_quality_report.md` for source-level profiling and validation.'])
    write_report(reports/'preprocessing_report.md','Preprocessing Report',[
        f'- Input files successfully processed: {len(normalized)}',f'- Aligned rows: {len(aligned)}',
        f'- Alignment: {align_meta["alignment"]}', '- Timestamps stored as timezone-aware UTC instants; local reporting timestamps are derived in Asia/Kolkata.',
        '- Missing values are preserved; no interpolation or imputation is applied.',
        '- Exact duplicate rows are removed; conflicting duplicate timestamps are excluded and counted.',
        '- Values outside configured physical bounds are set missing while original invalid values and flags are retained.',
        '- Statistical outliers are flagged, not removed.', '- Source-specific columns are retained to avoid silently choosing between conflicting providers.',
        '- No cluster replication, generation labels, or PV capacities are created.'])
    write_report(reports/'data_dictionary.md','Data Dictionary',[
        '| Column | Meaning | Unit / type |', '|---|---|---|',
        '| `timestamp_utc` | Canonical timestamp instant | timezone-aware UTC |',
        '| `timestamp_local` | Local reporting timestamp, when retained by source | Asia/Kolkata |',
        '| `ghi_w_m2__{source}` | Source-specific global horizontal irradiance | W/m², only when verified in config |',
        '| `temperature_c__{source}` | Source-specific 2 m air temperature | °C, only when verified in config |',
        '| `relative_humidity_pct__{source}` | Relative humidity | %, only when verified in config |',
        '| `cloud_cover_pct__{source}` | Cloud cover | %, only when verified in config |',
        '| `wind_speed_ms__{source}` | Wind speed | m/s, only when verified in config |',
        '| `hour_of_day`, `day_of_year`, `month`, `day_of_week` | Local calendar features | integer |',
        '| `is_weekend` | Weekend flag | 0/1 |',
        '| `hour_sin`, `hour_cos`, `day_of_year_sin`, `day_of_year_cos` | Cyclical time encodings | dimensionless |',
        '| `ghi_lag_*` | Past irradiance values, only if one unambiguous GHI series exists | W/m² |',
        '| `ghi_rolling_*` | Shifted trailing-window irradiance statistics | W/m² or W²/m⁴ |'])
    write_json(reports/'source_metadata.json',{'sources':source_meta,'alignment':align_meta,'cleaning':cleaning,'outliers':outlier_reports,'eda':eda})
    summary={'status':'completed','files_discovered':len(files),'files_processed':len(normalized),'aligned_rows':len(aligned),'processed_outputs':[str(final_path)],'eda_plots':eda['plots_created']}
    write_json(reports/'run_summary.json',summary); logger.info('Phase 02 preprocessing completed: %s',summary); return summary


def main():
    parser=argparse.ArgumentParser(description='TX-ELE-02 Phase 02 data preprocessing')
    parser.add_argument('--config',default=str(Path(__file__).resolve().parents[1]/'config'/'preprocessing_config.yaml'))
    args=parser.parse_args(); result=run(Path(args.config).resolve()); print(json.dumps(result,indent=2,default=str))
    return 0 if result['status'] in {'completed','no_input_data'} else 1

if __name__=='__main__': raise SystemExit(main())
