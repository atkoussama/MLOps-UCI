"""Range les rapports d'un scénario. Usage : save_scenario.py accept|reject"""

import json
import shutil
import sys
from pathlib import Path

REPORTS = Path("reports")


def read(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def main() -> None:
    scenario = sys.argv[1]
    names = ["data_validation.json", "metrics.json", "quality_gate_decision.json"]
    if read("data_validation.json")["status"] == "FAILED":
        # arrêt avant prepare : les autres rapports datent d'une autre exécution
        actual, names = "reject", names[:1]
    else:
        actual = read("quality_gate_decision.json")["decision"].lower()
    if scenario != actual:
        raise SystemExit(f"Résultat actuel = {actual}, impossible d'enregistrer '{scenario}'")
    target = REPORTS / "scenarios" / scenario
    target.mkdir(parents=True, exist_ok=True)
    for old in target.glob("*.json"):
        old.unlink()
    for name in names:
        shutil.copy2(REPORTS / name, target / name)
    print(f"OK : {target} <- {names}")


if __name__ == "__main__":
    main()
