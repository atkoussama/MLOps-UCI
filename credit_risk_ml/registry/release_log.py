"""Journal d'audit des décisions de release (registre, sélection, promotion, rollback).

Chaque décision est écrite deux fois :
  - dans un fichier JSON dédié (ex. reports/registration.json) : dernier état ;
  - dans reports/release_history.jsonl : historique, une ligne par événement, jamais effacé.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

REPORTS = Path("reports")
HISTORY = REPORTS / "release_history.jsonl"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def write_report(name: str, payload: dict) -> Path:
    """Écrit reports/<name>.json et ajoute une ligne à l'historique."""
    REPORTS.mkdir(parents=True, exist_ok=True)
    payload = {"timestamp": now(), **payload}
    path = REPORTS / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with HISTORY.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"event": name, **payload}, ensure_ascii=False) + "\n")
    return path
