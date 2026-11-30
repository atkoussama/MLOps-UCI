"""Chargement du champion depuis le Model Registry (sans réentraînement)."""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.registry.common import ALIAS, MODEL_NAME, check_tags, tracking_uri


@dataclass
class LoadedModel:
    pipeline: Any
    version: str
    tags: dict
    threshold: float

    def probability(self, features: dict) -> float:
        frame = pd.DataFrame([features])[list(self.pipeline.feature_names_in_)]
        return float(self.pipeline.predict_proba(frame)[0, 1])


def load_champion() -> LoadedModel:
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "10")
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    import mlflow
    import mlflow.sklearn
    from mlflow import MlflowClient

    mlflow.set_tracking_uri(tracking_uri())
    version = MlflowClient().get_model_version_by_alias(MODEL_NAME, ALIAS)
    tags = dict(version.tags)
    threshold = check_tags(tags)  # refus avant même de charger le modèle
    pipeline = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version.version}")
    return LoadedModel(pipeline, str(version.version), tags, threshold)


def load_bundle(folder: Path) -> LoadedModel:
    """Modèle embarqué dans l'image ; refusé si son empreinte ou ses tags sont incohérents."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    threshold = check_tags(manifest["tags"])
    model_path = folder / "model.joblib"
    if sha256_file(model_path) != manifest["file_sha256"]:
        raise ValueError("Empreinte du modèle différente du manifeste")
    return LoadedModel(joblib.load(model_path), manifest["version"], manifest["tags"], threshold)


def load_model() -> LoadedModel:
    """MODEL_DIR défini : paquet local (conteneur). Sinon : alias champion du Registry."""
    folder = os.environ.get("MODEL_DIR")
    return load_bundle(Path(folder)) if folder else load_champion()
