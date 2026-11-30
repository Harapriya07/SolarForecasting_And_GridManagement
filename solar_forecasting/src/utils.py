from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]

def load_config():
    with (ROOT / "config" / "model_config.yaml").open(encoding="utf-8") as f:
        return yaml.safe_load(f)

def resolve_path(value: str) -> Path:
    return (ROOT / value).resolve()
