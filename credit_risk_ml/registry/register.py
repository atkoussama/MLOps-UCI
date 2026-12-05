"""Enregistre un candidat dans le Model Registry MLflow et pose un alias.

Le modèle est reconstruit à partir de candidates/<X>/model.joblib (versionné dans Git) :
le registre local n'est donc jamais une condition pour rejouer le projet.

Usage :
  python -m credit_risk_ml.registry.register A --alias champion
  python -m credit_risk_ml.registry.register B --alias challenger

Règles :
  1. un candidat REJECT est refusé AVANT tout appel à MLflow ;
  2. un même modèle (même empreinte SHA-256) n'est enregistré qu'une fois ;
  3. l'alias champion ne se pose ici que s'il est libre : ensuite, seul "promote"
     (ou "rollback") le déplace.
"""

import argparse
import json
from pathlib import Path

import joblib

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.modeling.tracking import check_server
from credit_risk_ml.registry.common import ALIAS, MODEL_NAME, tracking_uri
from credit_risk_ml.registry.register_initial import candidate_tags
from credit_risk_ml.registry.release_log import write_report

ALIASES = {"champion": ALIAS, "challenger": "challenger"}
EXPERIMENT = "credit-default-registry"


def refuse(candidate: str, reasons: list[str]) -> None:
    write_report(
        "registration",
        {"candidate": candidate, "status": "REFUSED", "reasons": reasons},
    )
    print(f"REFUSÉ : candidat {candidate} non enregistré : {'; '.join(reasons)}")
    raise SystemExit(2)


def find_version(client, sha: str):
    for version in client.search_model_versions(f"name='{MODEL_NAME}'"):
        if version.tags.get("model_sha256") == sha:
            return version
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", choices=["A", "B", "C", "D"])
    parser.add_argument("--alias", choices=list(ALIASES), default="challenger")
    args = parser.parse_args()
    folder = Path("candidates") / args.candidate

    # Règle 1 : le quality gate décide, avant même de toucher à MLflow.
    gate = json.loads((folder / "quality_gate_decision.json").read_text(encoding="utf-8"))
    if gate["decision"] != "ACCEPT":
        refuse(args.candidate, [f"quality gate = {gate['decision']}"] + gate.get("reasons", []))
    try:
        _, tags = candidate_tags(folder)  # cohérence modèle / manifeste / gate
    except ValueError as exc:
        refuse(args.candidate, [str(exc)])

    import mlflow
    import mlflow.sklearn
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    check_server(tracking_uri())
    mlflow.set_tracking_uri(tracking_uri())
    client = MlflowClient()
    alias = ALIASES[args.alias]

    # Règle 3 : le champion existant n'est pas écrasé par un enregistrement.
    try:
        champion = client.get_model_version_by_alias(MODEL_NAME, ALIAS)
    except MlflowException:
        champion = None
    if (
        alias == ALIAS
        and champion is not None
        and champion.tags.get("model_sha256") != tags["model_sha256"]
    ):
        refuse(
            args.candidate,
            [f"un champion existe déjà (version {champion.version}) : utilisez promote"],
        )

    # Règle 2 : un seul enregistrement par empreinte de modèle.
    version = find_version(client, tags["model_sha256"])
    status = "ALREADY_REGISTERED"
    registry_run_id = None
    if version is None:
        pipeline = joblib.load(folder / "model.joblib")
        mlflow.set_experiment(EXPERIMENT)
        with mlflow.start_run(run_name=f"register-{args.candidate}") as run:
            mlflow.set_tags({**tags, "source": "candidates/model.joblib"})
            info = mlflow.sklearn.log_model(
                pipeline, name="model", serialization_format="cloudpickle"
            )
            registry_run_id = run.info.run_id
        version = mlflow.register_model(info.model_uri, MODEL_NAME)
        for name, value in tags.items():
            client.set_model_version_tag(MODEL_NAME, version.version, name, value)
        status = "REGISTERED"

    client.set_registered_model_alias(MODEL_NAME, alias, version.version)
    write_report(
        "registration",
        {
            "candidate": args.candidate,
            "status": status,
            "model_name": MODEL_NAME,
            "version": str(version.version),
            "alias": alias,
            "model_sha256": tags["model_sha256"],
            "file_sha256": sha256_file(folder / "model.joblib"),
            "gate_decision": tags["gate_decision"],
            "training_run_id": tags["run_id"],
            "registry_run_id": registry_run_id,
        },
    )
    print(f"{status} : {MODEL_NAME} version {version.version} (candidat {args.candidate}) -> alias {alias}")


if __name__ == "__main__":
    main()
