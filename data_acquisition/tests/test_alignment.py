import pandas as pd
from src.align_datasets import align_frames

def test_outer_alignment_preserves_non_overlapping_timestamps():
    a=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T00:00Z','2026-01-01T01:00Z']),'ghi_w_m2':[10,20]})
    b=pd.DataFrame({'timestamp_utc':pd.to_datetime(['2026-01-01T01:00Z','2026-01-01T02:00Z']),'temperature_c':[25,26]})
    out,meta=align_frames([('solar',a),('weather',b)])
    assert len(out)==3 and meta['overlap_exists']
    assert 'ghi_w_m2__solar' in out and 'temperature_c__weather' in out
