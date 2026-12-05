"""Démonstration de soutenance, hors ligne (quelques secondes, aucun serveur requis).

1. Rejoue la chaîne P2 « à blanc » dans un dossier temporaire (les preuves du dépôt ne sont pas touchées) :
   dérive, performance différée, décision, résultat du ré-entraînement.
2. Compare chaque résultat aux rapports archivés : la chaîne est reproductible.
3. Provoque un échec contrôlé : l'enregistrement du candidat C (quality gate REJECT) est refusé.

Usage : python -m scripts.demo   (ou : make demo)
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ARCHIVE = Path("reports/monitoring")


def run(env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", *args], env=env, capture_output=True, text=True, check=False)


def show(result: subprocess.CompletedProcess, lines: int = 3) -> None:
    for line in (result.stdout.strip().splitlines() or result.stderr.strip().splitlines())[:lines]:
        print(f"   {line}")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        monitoring, reports = Path(tmp) / "monitoring", Path(tmp) / "reports"
        monitoring.mkdir()
        reports.mkdir()
        env = {**os.environ, "MONITORING_DIR": str(monitoring), "RELEASE_REPORTS_DIR": str(reports),
               "PYTHONPATH": "."}

        print("== 1. CAS NOMINAL : la chaîne rejouée à blanc")
        for title, module, shown in (("Dérive sans labels", "credit_risk_ml.monitoring.drift", 2),
                                     ("Performance différée", "credit_risk_ml.monitoring.performance", 4),
                                     ("Décision opérationnelle", "credit_risk_ml.monitoring.action", 2),
                                     ("Ré-entraînement (contrôle)", "credit_risk_ml.retraining.holdout", 2)):
            print(f"-- {title}")
            result = run(env, module)
            show(result, shown)
            if result.returncode != 0:
                raise SystemExit(f"Étape en échec : {module}")

        print("\n== 2. REPRODUCTIBILITÉ : résultat rejoué = rapport archivé ?")
        checks = {
            "dérive week_2 (statut, variables)": lambda a, b: (a["incident"]["status"], a["incident"]["drifted_features"])
            == (b["incident"]["status"], b["incident"]["drifted_features"]),
            "performance week_2 (statut, coût)": lambda a, b: (a["assessment"]["status"],
                                                                a["champion"]["metrics"]["cost_per_client"])
            == (b["assessment"]["status"], b["champion"]["metrics"]["cost_per_client"]),
            "action": lambda a, b: a["action"] == b["action"],
            "ré-entraînement (gain, verdict)": lambda a, b: (a["holdout_cost_gain"], a["status"])
            == (b["holdout_cost_gain"], b["status"]),
        }
        files = {"dérive week_2 (statut, variables)": "drift_report.json",
                 "performance week_2 (statut, coût)": "performance_week_2.json",
                 "action": "action.json", "ré-entraînement (gain, verdict)": "retraining_result.json"}
        for name, same in checks.items():
            ok = same(load(monitoring / files[name]), load(ARCHIVE / files[name]))
            results.append(ok)
            print(f"   [{'ok ' if ok else 'ÉCART'}] {name}")

        print("\n== 3. ÉCHEC CONTRÔLÉ : enregistrer le candidat C (quality gate REJECT)")
        result = run(env, "credit_risk_ml.registry.register", "C", "--alias", "challenger")
        show(result, 2)
        refused = result.returncode == 2
        results.append(refused)
        print(f"   [{'ok ' if refused else 'ÉCHEC'}] refus attendu (code de sortie 2) : code = {result.returncode}")
    ok = all(results)
    print("\nDÉMO " + ("RÉUSSIE : nominal reproduit et échec contrôlé constaté." if ok else "EN ÉCHEC."))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
