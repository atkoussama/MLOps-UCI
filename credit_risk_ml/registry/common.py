"""Constantes et contrôles partagés du Model Registry."""

import os

MODEL_NAME = "credit-default"  # identique partout : la partie "exploiter" en dépend
ALIAS = "champion"
REQUIRED_TAGS = ["candidate", "run_id", "data_sha256", "model_sha256", "git_commit",
                 "gate_decision", "decision_threshold"]


def tracking_uri() -> str:
    return os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")


def check_tags(tags: dict) -> float:
    """Refuse un modèle non accepté ou au manifeste incomplet. Renvoie le seuil."""
    missing = [name for name in REQUIRED_TAGS if not tags.get(name)]
    if missing:
        raise ValueError(f"Manifeste incomplet : {missing}")
    if tags["gate_decision"] != "ACCEPT":
        raise ValueError(f"Modèle non accepté par le quality gate : {tags['gate_decision']}")
    threshold = float(tags["decision_threshold"])
    if not 0 < threshold < 1:
        raise ValueError(f"Seuil incohérent : {threshold}")
    return threshold
