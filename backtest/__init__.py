from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_config(path=ROOT / "config.yaml"):
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["prices_csv"] = ROOT / cfg["prices_csv"]
    cfg["tbill_csv"] = ROOT / cfg["tbill_csv"]
    return cfg
