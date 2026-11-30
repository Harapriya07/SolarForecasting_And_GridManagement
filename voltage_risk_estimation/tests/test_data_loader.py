import pandas as pd
import pytest
from pathlib import Path
from src.data_loader import load_phase09

def test_missing_phase09_input(tmp_path):
    with pytest.raises(FileNotFoundError): load_phase09(tmp_path,'Asia/Kolkata')
