from pathlib import Path
import yaml

def project_root() -> Path:
    return Path(__file__).resolve().parents[1]

def load_config(path=None):
    config_path = Path(path) if path else project_root() / "config" / "injection_config.yaml"
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def ensure_dirs():
    root = project_root()
    for rel in ["data/input", "data/interim", "data/output", "reports", "visualizations"]:
        (root / rel).mkdir(parents=True, exist_ok=True)
    return root
