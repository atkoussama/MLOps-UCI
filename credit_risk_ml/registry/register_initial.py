"""Enregistre le candidat A et pose l'alias champion.

Usage : python -m credit_risk_ml.registry.register_initial
"""

import json
from pathlib import Path

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.modeling.tracking import check_server
from credit_risk_ml.registry.common import ALIAS, MODEL_NAME, check_tags, tracking_uri

CANDIDATE = Path("candidates/A")


def candidate_tags(folder: Path) -> tuple[str, dict]:
    """URI du modèle et tags, après vérification de la cohérence des preuves."""
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    gate = json.loads((folder / "quality_gate_decision.json").read_text(encoding="utf-8"))
    digest = sha256_file(folder / "model.joblib")
    if not digest == manifest["model_sha256"] == gate["model_version"]:
        raise ValueError("Modèle, manifeste et décision du gate ne correspondent pas")
    if manifest["git_dirty"]:
        raise ValueError("Modèle entraîné avec un code non committé")
    tags = {
        name: str(manifest[name])
        for name in ["candidate", "run_id", "data_sha256", "model_sha256", "git_commit",
                     "decision_threshold"]
    }
    tags["gate_decision"] = gate["decision"]
    check_tags(tags)
    return manifest["model_uri"], tags


def main() -> None:
    import mlflow
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    model_uri, tags = candidate_tags(CANDIDATE)
    check_server(tracking_uri())
    mlflow.set_tracking_uri(tracking_uri())
    client = MlflowClient()
    try:
        current = client.get_model_version_by_alias(MODEL_NAME, ALIAS)
    except MlflowException:
        current = None
    if current is not None:
        if current.tags.get("model_sha256") == tags["model_sha256"]:
            print(f"Déjà fait : {MODEL_NAME} version {current.version} est {ALIAS}")
            return
        raise SystemExit(f"Un autre champion existe (version {current.version}) : arrêt")

    version = mlflow.register_model(model_uri, MODEL_NAME).version
    for name, value in tags.items():
        client.set_model_version_tag(MODEL_NAME, version, name, value)
    client.set_registered_model_alias(MODEL_NAME, ALIAS, version)
    print(f"OK : {MODEL_NAME} version {version} avec l'alias {ALIAS}")


if __name__ == "__main__":
    main()
