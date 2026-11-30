"""Écrit le contrat d'API dans contracts/openapi.json."""

import json
from pathlib import Path

from credit_risk_ml.api.app import app


def main() -> None:
    path = Path("contracts/openapi.json")
    content = json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False)
    path.write_text(content + "\n", encoding="utf-8")
    print(f"OK : {path}")


if __name__ == "__main__":
    main()
