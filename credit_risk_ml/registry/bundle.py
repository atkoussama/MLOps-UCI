"""Paquet de modèle autonome (modèle + tags + empreinte) pour le conteneur.

Usage : python -m credit_risk_ml.registry.bundle champion|reference
  champion  : exporte le champion du Registry MLflow (en local)
  reference : construit à partir de candidates/A (CI, sans serveur MLflow)
"""

import json
import shutil
import sys
from pathlib import Path

import joblib

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.registry.common import check_tags
from credit_risk_ml.registry.register_initial import CANDIDATE, candidate_tags

BUNDLE = Path("serving/bundle")


def write_manifest(folder: Path, version: str, tags: dict) -> None:
    check_tags(tags)
    manifest = {
        "version": version,
        "tags": tags,
        "file_sha256": sha256_file(folder / "model.joblib"),
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def build_reference(folder: Path = BUNDLE) -> None:
    _, tags = candidate_tags(CANDIDATE)  # vérifie modèle, manifeste et gate
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CANDIDATE / "model.joblib", folder / "model.joblib")
    write_manifest(folder, "reference-A", tags)


def build_champion(folder: Path = BUNDLE) -> None:
    from credit_risk_ml.api.model import load_champion

    model = load_champion()  # refuse un modèle non ACCEPT
    folder.mkdir(parents=True, exist_ok=True)
    joblib.dump(model.pipeline, folder / "model.joblib")
    write_manifest(folder, model.version, model.tags)


def main() -> None:
    builders = {"champion": build_champion, "reference": build_reference}
    kind = sys.argv[1]
    builders[kind]()
    print(f"OK : {BUNDLE} ({kind})")


if __name__ == "__main__":
    main()
