"""Manifeste de release : source de vérité du champion actuellement servi.

Usage : python -m credit_risk_ml.registry.manifest   (ou : make release-manifest)
Écrit reports/release_manifest.json. À comparer avec GET /model-info de l'API.
"""

import contextlib
import json
import subprocess
from pathlib import Path

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.modeling.tracking import check_server
from credit_risk_ml.registry.common import MODEL_NAME, tracking_uri
from credit_risk_ml.registry.release_log import write_report
from credit_risk_ml.registry.selection import POLICY, load_policy

BUNDLE = Path("serving/bundle/manifest.json")


def git_head() -> str:
    """Commit courant ; "unknown" si Git est indisponible (ne bloque jamais une release)."""
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], check=False, capture_output=True, text=True
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def image_info(tag: str = "credit-default-api:local") -> dict | None:
    """Identifiant de l'image Docker locale, si Docker est disponible et l'image construite."""
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", tag, "--format", "{{.Id}}"],
            check=False, capture_output=True, text=True,
        )
    except OSError:
        return None
    return {"tag": tag, "id": result.stdout.strip()} if result.returncode == 0 else None


def build_manifest(client, policy: dict) -> dict:
    aliases = policy["aliases"]
    champion = client.get_model_version_by_alias(MODEL_NAME, aliases["champion"])
    tags = dict(champion.tags)
    manifest = {
        "model_name": MODEL_NAME,
        "alias": aliases["champion"],
        "version": str(champion.version),
        "candidate": tags["candidate"],
        "training_run_id": tags["run_id"],
        "data_sha256": tags["data_sha256"],
        "model_sha256": tags["model_sha256"],
        "quality_gate": tags["gate_decision"],
        "decision_threshold": tags["decision_threshold"],
        "training_git_commit": tags["git_commit"],
        "release_git_commit": git_head(),
        "policy_sha256": sha256_file(POLICY),
        "previous_version": None,
        "previous_candidate": None,
        "serving_bundle": None,
        "docker_image": image_info(),  # None tant que make docker-build n'a pas été lancé
    }
    from mlflow.exceptions import MlflowException

    with contextlib.suppress(MlflowException):  # pas d'alias previous avant la 1re promotion
        previous = client.get_model_version_by_alias(MODEL_NAME, aliases["previous"])
        manifest["previous_version"] = str(previous.version)
        manifest["previous_candidate"] = previous.tags.get("candidate")
    if BUNDLE.exists():
        bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
        manifest["serving_bundle"] = {
            "version": bundle["version"],
            "file_sha256": bundle["file_sha256"],
            "matches_champion": bundle["tags"].get("model_sha256") == tags["model_sha256"],
        }
    return manifest


def write_release_manifest(client=None, policy: dict | None = None) -> dict:
    import mlflow
    from mlflow import MlflowClient

    policy = policy or load_policy()
    if client is None:
        check_server(tracking_uri())
        mlflow.set_tracking_uri(tracking_uri())
        client = MlflowClient()
    manifest = build_manifest(client, policy)
    write_report("release_manifest", manifest)
    return manifest


def main() -> None:
    manifest = write_release_manifest()
    print(
        f"release_manifest.json : {manifest['model_name']} version {manifest['version']} "
        f"(candidat {manifest['candidate']}), gate {manifest['quality_gate']}"
    )


if __name__ == "__main__":
    main()
