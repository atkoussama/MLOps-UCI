"""Journal d'audit des décisions de release (registre, sélection, promotion, rollback).

Chaque décision est écrite :
  - dans un fichier JSON dédié (ex. reports/promotion_decision.json) : dernier état ;
  - dans reports/release_history.jsonl : historique, une ligne par événement, jamais effacé ;
  - si la variable RELEASE_SCENARIO est définie : aussi dans
    reports/scenarios/release/<scénario>/ (les preuves d'un scénario ne sont jamais écrasées).
"""

import json
import os
from datetime import UTC, datetime
from pathlib import Path

REPORTS = Path(os.environ.get("RELEASE_REPORTS_DIR", "reports"))  # réglable (démo, tests)
HISTORY = REPORTS / "release_history.jsonl"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def write_report(name: str, payload: dict) -> Path:
    """Écrit reports/<name>.json et ajoute une ligne à l'historique."""
    REPORTS.mkdir(parents=True, exist_ok=True)
    payload = {"timestamp": now(), **payload}
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    path = REPORTS / f"{name}.json"
    path.write_text(text, encoding="utf-8")
    scenario = os.environ.get("RELEASE_SCENARIO", "").strip()
    if scenario:
        folder = REPORTS / "scenarios" / "release" / scenario
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.json").write_text(text, encoding="utf-8")
    with HISTORY.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"event": name, **payload}, ensure_ascii=False) + "\n")
    return path
