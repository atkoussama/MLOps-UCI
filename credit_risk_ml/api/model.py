"""Chargement du champion depuis le Model Registry (sans réentraînement)."""

import os
from dataclasses import dataclass
from typing import Any

import pandas as pd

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
