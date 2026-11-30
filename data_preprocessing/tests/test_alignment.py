import pandas as pd
from src.align_datasets import align_frames

def test_outer_alignment_preserves_non_overlapping_timestamps():
    a=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T00:00Z','2026-01-01T01:00Z']),'ghi_w_m2':[10,20]})
    b=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T01:00Z','2026-01-01T02:00Z']),'temperature_c':[25,26]})
    out,meta=align_frames([('solar',a),('weather',b)])
    assert len(out)==3 and meta['overlap_exists']
    assert 'ghi_w_m2__solar' in out and 'temperature_c__weather' in out

def test_half_hour_offset_has_coverage_overlap_but_no_exact_timestamp_overlap():
    a=pd.DataFrame({'timestamp_utc':pd.date_range('2024-01-01 00:00Z',periods=4,freq='h'),'ghi_w_m2':[1,2,3,4]})
    b=pd.DataFrame({'timestamp_utc':pd.date_range('2024-01-01 00:30Z',periods=4,freq='h'),'temperature_c':[20,21,22,23]})
    _,meta=align_frames([('utc_source',a),('local_source',b)])
    assert meta['overlap_exists'] is True
    assert meta['exact_timestamp_overlap'] is False
    assert meta['exact_common_timestamp_count']==0
