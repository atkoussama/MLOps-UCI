"""Copie les sorties du dernier entraînement. Usage : snapshot.py DOSSIER"""

import shutil
import sys
from pathlib import Path

FILES = ["run_manifest.json", "metrics.json", "probabilities.json"]


def main() -> None:
    target = Path(sys.argv[1])
    files = FILES + (["model.joblib"] if "candidates" in target.parts else [])
    if "candidates" in target.parts:
        files.remove("probabilities.json")
    target.mkdir(parents=True, exist_ok=True)
    for name in files:
        shutil.copy2(Path("models") / name, target / name)
    print(f"OK : {target}")


if __name__ == "__main__":
    main()
