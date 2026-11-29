"""Lecture de la configuration et empreintes."""

import hashlib
import json
from pathlib import Path

import yaml

CONFIG_PATH = Path("configs/train.yaml")


def load_config(candidate: str = "A", path: Path = CONFIG_PATH) -> dict:
    """Configuration effective d'un candidat (base + surcharge)."""
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    candidates = config.pop("candidates")
    if candidate not in candidates:
        raise SystemExit(f"Candidat inconnu : {candidate} (choix : {list(candidates)})")
    config.update(candidates[candidate])
    config["candidate"] = candidate
    return config


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha256_config(config: dict) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


def sha256_code(root: Path = Path("credit_risk_ml")) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*.py")):
        digest.update(path.as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()
