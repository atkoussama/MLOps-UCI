"""Mesure l'amélioration réelle du candidat D sur le contrôle de la semaine 2 (jamais vu).

Usage : python -m credit_risk_ml.retraining.holdout   (ou : make retraining-result)

Compare le champion actuel et D sur week_2_holdout, avec les mêmes coûts métier, puis applique
les critères de succès de configs/monitoring.yaml (section retraining).
"""

import json
from pathlib import Path

import pandas as pd

from credit_risk_ml.modeling.config import load_config as load_train_config
from credit_risk_ml.monitoring import journal
from credit_risk_ml.monitoring.operational import RELEASE_MANIFEST, load_config
from credit_risk_ml.monitoring.performance import load_candidate, score

TARGET = "default_next_month"


def verdict(gate_decision: str, cost_gain: float, criteria: dict) -> dict:
    checks = [
        {"rule": "gate", "expected": criteria["gate"], "value": gate_decision,
         "passed": gate_decision == criteria["gate"]},
        {"rule": "holdout_cost_gain", "expected": f">= {criteria['holdout_cost_gain']}",
         "value": round(cost_gain, 4), "passed": cost_gain >= criteria["holdout_cost_gain"]},
    ]
    ok = all(c["passed"] for c in checks)
    return {"status": "SUCCESS" if ok else "INSUFFICIENT", "checks": checks}


def main() -> None:
    config = load_config()
    settings = config["retraining"]
    holdout = pd.read_csv(settings["files"]["holdout"])
    manifest = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))
    costs = load_train_config()["business_costs"]
    champion, retrained = load_candidate(manifest["candidate"]), load_candidate(settings["candidate"])
    gate = json.loads(Path(f"candidates/{settings['candidate']}/quality_gate_decision.json").read_text("utf-8"))
    y = holdout[TARGET].reset_index(drop=True)
    m_champion, m_retrained = score(champion, holdout, y, costs), score(retrained, holdout, y, costs)
    gain = round(m_champion["cost_per_client"] - m_retrained["cost_per_client"], 4)
    result = verdict(gate["decision"], gain, settings["success_criteria"])
    report = {
        "timestamp": journal.now_iso(), "holdout_rows": len(holdout),
        "champion": {"candidate": manifest["candidate"], "version": manifest["version"],
                     "threshold": champion["threshold"], "holdout_metrics": m_champion,
                     "test_metrics": {k: round(champion["test"][k], 4) for k in
                                      ("recall", "precision", "f1", "cost_per_client")}},
        "retrained": {"candidate": settings["candidate"], "threshold": retrained["threshold"],
                      "holdout_metrics": m_retrained, "gate_decision": gate["decision"],
                      "test_metrics": {k: round(retrained["test"][k], 4) for k in
                                       ("recall", "precision", "f1", "cost_per_client")}},
        "holdout_cost_gain": gain, "criteria": settings["success_criteria"], **result,
        "interpretation": (
            "Le ré-entraînement améliore suffisamment le modèle." if result["status"] == "SUCCESS" else
            "Le ré-entraînement n'améliore pas assez le modèle : les labels n'ont pas changé, ce sont les "
            "entrées (PAY_0, LIMIT_BAL) qui ont changé ; le modèle ne peut pas retrouver l'information "
            "perdue. Piste : enquêter sur la qualité des données en amont avant toute promotion."),
    }
    path = journal.monitoring_dir() / "retraining_result.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Contrôle week_2 ({len(holdout)} lignes) | coût/client : champion {manifest['candidate']} "
          f"{m_champion['cost_per_client']:.3f} -> D {m_retrained['cost_per_client']:.3f} (gain {gain:+.3f})")
    print(f"Quality gate de D : {gate['decision']} | verdict : {result['status']}")
    print(report["interpretation"])


if __name__ == "__main__":
    main()
