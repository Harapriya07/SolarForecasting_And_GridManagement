from __future__ import annotations
from pathlib import Path
import pandas as pd
from .inspect_data import load_source, profile_frame


def profile_files(files: list[Path]) -> list[dict]:
    profiles = []
    for path in files:
        try: profiles.append(profile_frame(load_source(path), path))
        except Exception as exc: profiles.append({'filename': path.name, 'path': str(path), 'load_error': str(exc)})
    return profiles


def write_profile_report(profiles: list[dict], output: Path) -> None:
    lines = ['# Source Data Profiling', '', f'Files inspected: {len(profiles)}', '']
    if not profiles: lines += ['No supported CSV/JSON source files were found. No measurements were profiled.', '']
    for p in profiles:
        lines += [f"## {p['filename']}", '']
        if 'load_error' in p: lines += [f"- Load error: `{p['load_error']}`", '']; continue
        lines += [f"- Rows × columns: {p['rows']} × {p['columns_count']}", f"- Exact duplicate rows: {p['exact_duplicate_rows']}",
                  f"- Timestamp range: {p.get('date_start', 'not identified')} to {p.get('date_end', 'not identified')}",
                  f"- Timestamp parse failures: {p.get('timestamp_parse_failures', 'not assessed')}", '', '| Column | dtype | Missing | Missing % | Unique |', '|---|---|---:|---:|---:|']
        for c in p['columns']: lines.append(f"| {c['name']} | {c['dtype']} | {c['missing_count']} | {c['missing_pct']} | {c['unique_values']} |")
        lines.append('')
    output.parent.mkdir(parents=True, exist_ok=True); output.write_text('\n'.join(lines), encoding='utf-8')
