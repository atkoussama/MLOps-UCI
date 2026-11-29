"""Vérifie que l'environnement est prêt."""

import importlib
import sys

MODULES = ["pandas", "sklearn", "mlflow", "dvc", "pandera", "pytest", "httpx", "fastapi",
           "uvicorn", "pydantic", "joblib", "yaml", "prometheus_client", "ucimlrepo"]

errors = []
if sys.version_info[:2] != (3, 13):
    errors.append(f"Python 3.13 requis, trouvé {sys.version.split()[0]}")
for name in MODULES:
    try:
        importlib.import_module(name)
    except ImportError as exc:
        errors.append(f"{name} : {exc}")

print(f"Python {sys.version.split()[0]}")
if errors:
    print("\n".join(["ECHEC :", *errors]))
    sys.exit(1)
print(f"OK : {len(MODULES)} modules importés")
