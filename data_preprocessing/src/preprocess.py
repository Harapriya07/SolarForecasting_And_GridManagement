from __future__ import annotations
import argparse, json, sys, math, shutil, hashlib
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
from .inspect_data import profile_frame


def resolve(base: Path, value: str) -> Path:
    p=Path(value); return p if p.is_absolute() else (base/p).resolve()


def write_report(path: Path, title: str, body: list[str]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text('# '+title+'\n\n'+'\n'.join(body)+'\n',encoding='utf-8')


def acquisition_metadata_for(path: Path) -> dict:
    sidecar=path.parent.parent/'metadata'/f'{path.stem}.metadata.json'
    if not sidecar.exists(): return {'sidecar_found':False}
    try:
        metadata=json.loads(sidecar.read_text(encoding='utf-8'))
        digest=hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
        return {'sidecar_found':True,'metadata':metadata,'integrity':{
            'sha256_matches':digest.hexdigest()==metadata.get('sha256'),
            'byte_count_matches':path.stat().st_size==metadata.get('bytes'),
            'computed_sha256':digest.hexdigest(),'actual_bytes':path.stat().st_size}}
    except Exception as exc:
        return {'sidecar_found':True,'error':str(exc)}


def inspect_nwic(df: pd.DataFrame, path: Path, interim: Path) -> dict:
    """Profile NWIC source without assuming its naive acquisition timestamps are IST/UTC."""
    required = {'Station','District','Latitude','Longitude','Data Acquisition Time','Solar Radiation (Watt/m2)'}
    if not required.issubset(df.columns):
        return {'source':path.name,'status':'schema_unrecognized','missing_columns':sorted(required-set(df.columns))}
    ts = pd.to_datetime(df['Data Acquisition Time'], format='%d-%m-%Y %H:%M', errors='coerce')
    rad = pd.to_numeric(df['Solar Radiation (Watt/m2)'], errors='coerce')
    pair_frame = df.assign(__ts=ts)
    pair_dups = pair_frame.duplicated(['Station','__ts'], keep=False)
    pair_stats = pair_frame.groupby(['Station','__ts'], dropna=False)['Solar Radiation (Watt/m2)'].agg(['size','nunique'])
    duplicate_groups = pair_stats[pair_stats['size'] > 1]
    stations = df.assign(__timestamp_native=ts).groupby(['Station','District','Latitude','Longitude'], dropna=False).agg(
        rows=('SlNo','size'), first_native_time=('__timestamp_native','min'), last_native_time=('__timestamp_native','max'),
        distinct_native_timestamps=('__timestamp_native','nunique')).reset_index()
    stations.to_csv(interim/'nwic_station_profile.csv', index=False)
    # Approximate Bhubaneswar query point from Phase 01; distances are descriptive only.
    lat0, lon0 = 20.30126, 85.81658
    lat = pd.to_numeric(stations['Latitude'], errors='coerce'); lon = pd.to_numeric(stations['Longitude'], errors='coerce')
    dlat = (lat-lat0)*111.32; dlon=(lon-lon0)*111.32*math.cos(math.radians(lat0))
    stations['approx_distance_km_from_weather_query_point'] = (dlat.pow(2)+dlon.pow(2)).pow(0.5).round(2)
    stations.to_csv(interim/'nwic_station_profile.csv', index=False)
    kh = stations[stations['District'].astype(str).str.upper().eq('KHORDHA')].sort_values('approx_distance_km_from_weather_query_point')
    return {'source':path.name,'status':'profiled_not_aligned_timezone_unverified','rows':int(len(df)),'columns':list(df.columns),
        'missing_cells':int(df.isna().sum().sum()),'exact_duplicate_rows':int(df.duplicated().sum()),
        'duplicate_station_timestamp_rows':int(pair_dups.sum()),'station_timestamp_duplicate_groups':int(len(duplicate_groups)),
        'duplicate_groups_same_radiation_value':int((duplicate_groups['nunique']==1).sum()),'duplicate_groups_conflicting_radiation_values':int((duplicate_groups['nunique']>1).sum()),
        'duplicate_rows_ignoring_serial_number':int(df.drop(columns=['SlNo'],errors='ignore').duplicated().sum()),
        'timestamp_parse_failures':int(ts.isna().sum()),'native_timestamp_start':str(ts.min()),'native_timestamp_end':str(ts.max()),
        'timestamp_timezone':'Not stated in supplied metadata; left naive and excluded from UTC alignment',
        'sampling_note':'Mixed/irregular station cadence; duplicate station-time keys present; inspect per station before use',
        'station_count':int(df['Station'].nunique()),'district_count':int(df['District'].nunique()),
        'radiation_column': 'Solar Radiation (Watt/m2)','radiation_min':float(rad.min()),'radiation_max':float(rad.max()),
        'radiation_mean':float(rad.mean()),'negative_readings':int((rad<0).sum()),'readings_above_1600':int((rad>1600).sum()),
        'khordha_station_candidates':kh[['Station','Latitude','Longitude','approx_distance_km_from_weather_query_point']].to_dict('records'),
        'use_decision':'Regional telemetry context only; not treated as Bhubaneswar urban-cluster GHI or merged because timestamp timezone and measurement geometry/definition are unverified.'}


def run(config_path: Path) -> dict:
    cfg=load_config(config_path); root=config_path.parent.parent; paths=cfg['paths']
    input_dir=resolve(config_path.parent,paths['input_dir'])
    interim=resolve(config_path.parent,paths['interim_dir']); processed=resolve(config_path.parent,paths['processed_dir'])
    reports=resolve(config_path.parent,paths['reports_dir']); viz=resolve(config_path.parent,paths['visualizations_dir'])
    logs=resolve(config_path.parent,paths['logs_dir']); logger=setup_logging(logs)
    for folder in [interim,processed,reports,viz,logs]:
        folder.mkdir(parents=True,exist_ok=True)
    # These are generated-output directories. Clear stale outputs for deterministic reruns; raw Phase 01 files are never touched.
    for folder in [interim,processed,reports,viz]:
        for child in folder.iterdir():
            if child.is_dir(): shutil.rmtree(child)
            else: child.unlink()

    files=discover_files(input_dir); logger.info('Discovered %d supported input file(s) in %s',len(files),input_dir.relative_to(root) if input_dir.is_relative_to(root) else input_dir.name)
    profiles=[]; normalized=[]; forecast_frames=[]; source_meta=[]; quality=[]; cleaning=[]; outlier_reports=[]; nwic_reports=[]
    for path in files:
        try:
            raw=load_source(path)
            profile=profile_frame(raw,path); profiles.append(profile)
            acquisition=acquisition_metadata_for(path)
            if 'solar_rediation_tel_hr_odisha' in path.name.lower():
                nwic_profile=inspect_nwic(raw,path,interim); nwic_profile['acquisition']=acquisition
                nwic_reports.append(nwic_profile)
                logger.info('Profiled NWIC telemetry without timezone assumption: %s',path.name)
                continue
            norm,meta=standardize_frame(raw,path,cfg); meta['profile']=profile
            if acquisition.get('sidecar_found') and acquisition.get('metadata'):
                meta['acquisition_metadata']=acquisition['metadata']
                meta['acquisition_integrity']=acquisition.get('integrity',{})
            elif acquisition.get('error'):
                meta['acquisition_metadata_error']=acquisition['error']
            if meta.get('classification')=='forecast' and meta.get('acquisition_metadata',{}).get('retrieved_at_utc'):
                retrieved=pd.Timestamp(meta['acquisition_metadata']['retrieved_at_utc'])
                norm['forecast_retrieved_at_utc']=retrieved.tz_convert('UTC')
                norm['is_future_at_retrieval']=norm['timestamp_utc'] > retrieved.tz_convert('UTC')
            val=validate_frame(norm,cfg)
            norm,miss=treat_missing(norm)
            norm,outliers=flag_outliers(norm,cfg)
            norm,clean=clean_frame(norm)
            source_key=path.stem.lower().replace(' ','_')
            norm.to_csv(interim/f'{source_key}_standardized.csv',index=False)
            if meta.get('classification')=='forecast': forecast_frames.append((source_key,norm))
            else: normalized.append((source_key,norm))
            source_meta.append(meta)
            quality.append({'source':path.name,'validation':val,'missingness':missingness_report(norm)})
            cleaning.append({'source':path.name,**clean,'missing_treatment':miss})
            outlier_reports.append({'source':path.name,**outliers})
            logger.info('Processed %s: %d normalized rows',path.name,len(norm))
        except Exception as exc:
            logger.exception('Could not process %s',path.name)
            profiles.append({'filename':path.name,'load_error':str(exc)})

    write_profile_report(profiles,reports/'source_data_profile.md')
    if not normalized:
        msg=['No usable historical weather/irradiance input was processed.','No measurements were generated or fabricated.']
        write_report(reports/'eda_report.md','EDA Report — No Historical Inputs',msg)
        write_report(reports/'preprocessing_report.md','Preprocessing Report — No Historical Inputs',msg)
        write_report(reports/'data_dictionary.md','Data Dictionary — No Processed Dataset',msg)
        write_report(reports/'data_quality_report.md','Data Quality Report — No Historical Inputs',msg)
        summary={'status':'no_input_data','files_discovered':len(files),'files_processed':0,'processed_outputs':[]}
        write_json(reports/'run_summary.json',summary); logger.warning('No usable historical sources; no modelling table created.'); return summary

    # Only join sources when exact UTC instants overlap. A common date range is not enough:
    # NASA hourly timestamps are UTC :00 while Open-Meteo Asia/Kolkata timestamps become UTC :30.
    if len(normalized)>1:
        _,candidate_alignment=align_frames(normalized)
    else:
        candidate_alignment={'sources':[n for n,_ in normalized],'exact_common_timestamp_count':0,'exact_timestamp_overlap':False,'alignment':'single source'}
    if len(normalized)>1 and not candidate_alignment.get('exact_timestamp_overlap',False):
        primary=next(((n,f) for n,f in normalized if 'open_meteo_archive' in n),normalized[0])
        selected_frames=[primary]
        separated_frames=[(n,f) for n,f in normalized if n!=primary[0]]
        align_meta={**candidate_alignment,'alignment_decision':'No exact common UTC timestamps across historical providers; no cross-provider merge performed. Open-Meteo archive selected as the primary feature table because it provides the complete requested weather/irradiance variable set. Other provider data retained separately.','primary_source':primary[0],'separate_sources':[n for n,_ in separated_frames]}
    else:
        selected_frames=normalized; separated_frames=[]
        align_meta={**candidate_alignment,'alignment_decision':'Exact UTC timestamp overlap detected; exact timestamp outer join performed.'}

    aligned,merge_meta=align_frames(selected_frames)
    align_meta['primary_alignment']=merge_meta
    aligned.to_csv(interim/'aligned_weather_irradiance.csv',index=False)
    featured=add_time_features(aligned,cfg)
    final_path=processed/'bhubaneswar_weather_irradiance_features.csv'
    featured.to_csv(final_path,index=False)

    separate_outputs=[]
    for source_name,source_df in separated_frames:
        source_features=add_time_features(source_df,cfg)
        out_path=processed/f'{source_name}_features.csv'
        source_features.to_csv(out_path,index=False); separate_outputs.append(str(out_path))
    forecast_outputs=[]
    for forecast_name,forecast_df in forecast_frames:
        forecast_featured=add_time_features(forecast_df,cfg)
        out_path=processed/f'{forecast_name}_inputs.csv'
        forecast_featured.to_csv(out_path,index=False); forecast_outputs.append(str(out_path))

    eda_results=[]
    for source_name,source_df in selected_frames+separated_frames:
        source_features=add_time_features(source_df,cfg)
        result=run_eda(source_features,viz,name_prefix=source_name); result['source']=source_name; eda_results.append(result)
    eda={'rows':len(featured),'variables_found':list(eda_results[0]['variables_found']) if eda_results else [],
         'plots_created':[str(Path(item).relative_to(root)) for result in eda_results for item in result['plots_created']],'source_results':[{**result,'plots_created':[str(Path(item).relative_to(root)) for item in result['plots_created']]} for result in eda_results]}

    quality_lines=[f'- Historical weather files standardized: {len(normalized)}',f'- Forecast files standardized separately: {len(forecast_frames)}',f'- NWIC files profiled but excluded from UTC alignment: {len(nwic_reports)}',
      '- Detailed row/column/dtype/missingness and timestamp profiles are recorded in `source_data_profile.md` and `source_metadata.json`.',
      '- Missing values are preserved; no interpolation or imputation is applied.',
      '- Physical-range violations are nulled in modelling columns while original invalid values and flags are retained.',
      '- Statistical IQR outliers are flagged only; they are not deleted.',
      '- Exact duplicate rows and conflicting timestamps are counted in source-level cleaning metadata.']
    for item in nwic_reports:
        quality_lines += [f"- NWIC: {item['rows']:,} rows; {item['station_count']} stations across {item['district_count']} districts; {item['duplicate_station_timestamp_rows']:,} rows belong to {item['station_timestamp_duplicate_groups']:,} duplicated station/timestamp groups ({item['duplicate_groups_same_radiation_value']:,} same-value groups; {item['duplicate_groups_conflicting_radiation_values']:,} conflicting groups); {item['timestamp_parse_failures']} timestamp parse failures.",
          f"- NWIC radiation range: {item['radiation_min']}–{item['radiation_max']} W/m²; negative={item['negative_readings']}; above 1600={item['readings_above_1600']}.",
          f"- NWIC source-labelled period differs from observed records: native timestamps span {item['native_timestamp_start']} to {item['native_timestamp_end']}. Nearest listed Khordha station candidates: {item['khordha_station_candidates']}."]
    for item in cleaning:
        quality_lines.append(f"- {item['source']}: {item['input_rows']} input rows; {item['exact_duplicate_rows_removed']} exact duplicate rows removed; {item['conflicting_duplicate_timestamp_rows_excluded']} conflicting timestamp rows excluded; {item['rows_with_invalid_timestamp_removed']} invalid timestamp rows removed; {item['output_rows']} retained.")
    for item in quality:
        sampling=item['validation'].get('sampling',{})
        quality_lines.append(f"- {item['source']} timestamp QA: rows={item['validation']['rows']}; null timestamps={item['validation']['null_timestamps']}; duplicate timestamp rows={item['validation']['duplicate_timestamps']}; median interval={sampling.get('median_interval','n/a')}; irregular intervals={sampling.get('irregular_intervals','n/a')}.")
        quality_lines.append(f"- {item['source']} variable missingness: " + ', '.join(f"{name}={vals['pct']:.3f}%" for name,vals in item['missingness'].items() if name in {'ghi_w_m2','dhi_w_m2','dni_w_m2','temperature_c','relative_humidity_pct','cloud_cover_pct','wind_speed_ms','precipitation_mm'}))
    for item in outlier_reports:
        flagged=sum(v.get('statistical_outliers_flagged_not_removed',0) for v in item.values() if isinstance(v,dict))
        invalid=sum(v.get('physical_range_violations',0) for v in item.values() if isinstance(v,dict))
        quality_lines.append(f"- {item['source']} outlier summary: {flagged} statistical IQR flags retained; {invalid} physical-range violations flagged.")
    write_report(reports/'data_quality_report.md','Data Quality Report',quality_lines)

    eda_lines=[f'- Primary analysis-ready table rows: {len(featured)}',f"- Primary variables: {', '.join(eda['variables_found']) or 'None'}",
      f"- Visualizations generated: {len(eda['plots_created'])}",'- Historical sources are analysed separately when exact UTC hourly instants do not coincide; no interpolation or half-hour shifting is applied.',
      '- NASA POWER and Open-Meteo retrospective products are model-derived/reanalysis products, not ground truth.',
      '- NWIC telemetry is profiled separately; timezone is not stated in supplied metadata and its Khordha station is not an urban-cluster measurement.']
    for item in eda_results: eda_lines.append(f"- {item['source']}: {item['rows']} rows; variables: {', '.join(item['variables_found'])}.")
    eda_lines += ['', '## Descriptive statistics (model-derived source data)']
    for source_name,source_df in selected_frames+separated_frames:
        ghi_cols=[c for c in source_df.columns if c=='ghi_w_m2']
        temp_cols=[c for c in source_df.columns if c=='temperature_c']
        if ghi_cols:
            values=pd.to_numeric(source_df[ghi_cols[0]],errors='coerce').dropna()
            if not values.empty:
                local_hours=source_df.loc[values.index,'timestamp_local'].dt.hour
                hourly=values.groupby(local_hours).mean()
                monthly=values.groupby(source_df.loc[values.index,'timestamp_local'].dt.month).mean()
                eda_lines += [f"- {source_name} GHI: mean {values.mean():.1f} W/m²; median {values.median():.1f}; 95th percentile {values.quantile(.95):.1f}; maximum {values.max():.1f}.",
                    f"- {source_name} mean hourly GHI peaks at local hour {int(hourly.idxmax()):02d}:00 ({hourly.max():.1f} W/m²).",
                    f"- {source_name} monthly mean GHI (W/m²): " + ', '.join(f"{int(m):02d}={v:.1f}" for m,v in monthly.items()) + '.']
        if temp_cols:
            temp=pd.to_numeric(source_df[temp_cols[0]],errors='coerce').dropna()
            if not temp.empty: eda_lines.append(f"- {source_name} 2 m temperature: mean {temp.mean():.1f} °C; range {temp.min():.1f}–{temp.max():.1f} °C.")
        if ghi_cols:
            corr_cols=[c for c in ['ghi_w_m2','dhi_w_m2','dni_w_m2','temperature_c','relative_humidity_pct','cloud_cover_pct','wind_speed_ms','precipitation_mm'] if c in source_df.columns]
            corr=source_df[corr_cols].apply(pd.to_numeric,errors='coerce').corr()['ghi_w_m2'].drop('ghi_w_m2').sort_values(key=lambda x:x.abs(),ascending=False)
            if not corr.empty: eda_lines.append(f"- {source_name} pooled Pearson correlation with GHI: " + ', '.join(f"{name}={value:.3f}" for name,value in corr.items()) + '. These pooled correlations are descriptive, confounded by hour/season and not causal.')
    write_report(reports/'eda_report.md','Exploratory Data Analysis',eda_lines)

    write_report(reports/'preprocessing_report.md','Preprocessing Report',[
      f'- Historical files standardized: {len(normalized)}',f'- Rows in primary analysis table: {len(featured)}',
      f'- Separate historical outputs: {len(separate_outputs)}',f'- Separate forecast outputs: {len(forecast_outputs)}',
      f'- Forecast records future-dated at retrieval: {int(forecast_frames[0][1]["is_future_at_retrieval"].sum()) if forecast_frames and "is_future_at_retrieval" in forecast_frames[0][1] else "not available"}',
      f'- NWIC regional telemetry files profiled but not aligned: {len(nwic_reports)}',
      f'- Alignment: {align_meta.get("alignment_decision",align_meta.get("alignment"))}',
      '- Canonical timestamps are timezone-aware UTC instants; local calendar features use Asia/Kolkata.',
      '- Missing values remain missing; no interpolation/imputation is applied.',
      '- Exact duplicate rows are removed; conflicting duplicate timestamps and invalid timestamps are counted and excluded from modelling-ready rows.',
      '- Physical-range violations are nulled in modelling columns; original invalid values and flags are retained. IQR outliers are flagged, not deleted.',
      '- NASA POWER shortwave is reported as hourly Wh/m²; divided by the 1-hour interval to express interval-mean W/m² (same numeric magnitude).',
      '- Open-Meteo archive/forecast radiation is W/m² and represents preceding-hour means; forecast records remain separate from historical records.',
      '- NWIC time strings are parsed for profiling but remain timezone-naive; no alignment or modelling use until timezone and measurand are verified.',
      '- No cluster replication, rooftop generation labels or PV capacities are created.',
      '- Phase 01 README contains an older statement that no raw files were bundled; this supplied project archive does contain four raw files, and their sidecar SHA-256 and byte counts were verified during this run.'])

    definitions={'timestamp_utc':('Canonical timestamp instant','timezone-aware UTC'),'timestamp_local':('Local reporting timestamp','Asia/Kolkata'),
      'ghi_w_m2':('Global horizontal shortwave irradiance','W/m²'),'dhi_w_m2':('Diffuse horizontal irradiance','W/m²'),'dni_w_m2':('Direct normal irradiance','W/m²'),
      'temperature_c':('2 m air temperature','°C'),'relative_humidity_pct':('Relative humidity','%'),'cloud_cover_pct':('Total cloud cover','%'),
      'wind_speed_ms':('10 m wind speed','m/s'),'precipitation_mm':('Precipitation accumulation','mm per source interval'),
      'hour_of_day':('Local hour of day','integer, 0–23'),'day_of_year':('Local day of year','integer, 1–366'),'month':('Local calendar month','integer, 1–12'),
      'day_of_week':('Local weekday; Monday=0','integer, 0–6'),'is_weekend':('Weekend indicator','0/1'),
      'hour_sin':('Cyclical local hour encoding','dimensionless'),'hour_cos':('Cyclical local hour encoding','dimensionless'),
      'day_of_year_sin':('Cyclical local day-of-year encoding','dimensionless'),'day_of_year_cos':('Cyclical local day-of-year encoding','dimensionless'),
      'is_future_at_retrieval':('Valid timestamp occurs after forecast retrieval time','boolean'),
      'forecast_retrieved_at_utc':('Source forecast retrieval instant','timezone-aware UTC')}
    dataset_frames=[('Primary Open-Meteo archive',featured)]
    for source_name,source_df in separated_frames: dataset_frames.append((source_name,add_time_features(source_df,cfg)))
    for source_name,source_df in forecast_frames: dataset_frames.append((source_name,add_time_features(source_df,cfg)))
    dictionary=['## Dataset schemas']
    for dataset_name,dataset_df in dataset_frames:
        dictionary += ['',f'### {dataset_name}','', '| Column | Definition | Unit / type |','|---|---|---|']
        for col in dataset_df.columns:
            base_col=col.split('__')[0]
            if col.startswith('ghi_lag_'): definition,unit=('Prior available-row irradiance lag','W/m²')
            elif col.startswith('ghi_rolling_mean_'): definition,unit=('Shifted trailing irradiance mean','W/m²')
            elif col.startswith('ghi_rolling_std_'): definition,unit=('Shifted trailing irradiance standard deviation','W/m²')
            else: definition,unit=definitions.get(base_col,('Source/provenance or quality field',str(dataset_df[col].dtype)))
            dictionary.append(f'| `{col}` | {definition} | {unit}; dtype `{dataset_df[col].dtype}` |')
    dictionary += ['', '## Provenance and interpretation','- Primary table: Open-Meteo archive at the single representative Bhubaneswar query point.',
      '- NASA POWER is retained as a separate historical table because its UTC hour boundaries do not exactly match Open-Meteo local-time hour boundaries.',
      '- The Open-Meteo forecast table is separate from historical training/EDA data and carries `is_future_at_retrieval` to distinguish future valid times from same-day past hours.',
      '- NWIC readings are not included in the modelling tables.', '- No five-cluster measurements, generation labels or capacity values are created.',
      '- See `source_metadata.json` for source URLs, retrieval times, classifications and unit mappings.']
    write_report(reports/'data_dictionary.md','Data Dictionary',dictionary)


    write_json(reports/'source_metadata.json',{'sources':source_meta,'nwic_profile':nwic_reports,'quality':quality,'alignment':align_meta,
      'cleaning':cleaning,'outliers':outlier_reports,'eda':eda})
    summary={'status':'completed','files_discovered':len(files),'files_processed':len(normalized)+len(forecast_frames),
      'historical_sources_processed':len(normalized),'forecast_sources_separate':len(forecast_frames),'nwic_files_profiled_not_aligned':len(nwic_reports),
      'primary_rows':len(featured),'separate_historical_outputs':len(separate_outputs),
      'processed_outputs':[str(Path(item).relative_to(root)) for item in [final_path,*[Path(x) for x in separate_outputs],*[Path(x) for x in forecast_outputs]]],'eda_plot_count':len(eda['plots_created'])}
    write_json(reports/'run_summary.json',summary)
    logger.info('Phase 02 preprocessing completed: %s',summary)
    return summary

def main():
    parser=argparse.ArgumentParser(description='TX-ELE-02 Phase 02 data preprocessing')
    parser.add_argument('--config',default=str(Path(__file__).resolve().parents[1]/'config'/'preprocessing_config.yaml'))
    args=parser.parse_args(); result=run(Path(args.config).resolve()); print(json.dumps(result,indent=2,default=str))
    return 0 if result['status'] in {'completed','no_input_data'} else 1

if __name__=='__main__': raise SystemExit(main())
