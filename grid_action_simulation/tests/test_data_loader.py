from pathlib import Path
import pytest
from src.data_loader import load_inputs

def test_missing_inputs(tmp_path):
    with pytest.raises(FileNotFoundError): load_inputs(tmp_path,{"phase09_output_dir":"p9","phase10_output_dir":"p10","timezone":"Asia/Kolkata"})
