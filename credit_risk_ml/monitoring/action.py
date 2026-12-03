"""Décision opérationnelle : transforme les signaux en une action proportionnée.

Usage : python -m credit_risk_ml.monitoring.action   (ou : make action)

Entrées : rapport de dérive (sans labels), performance différée (avec labels), version précédente.
Sortie  : reports/monitoring/action.json (+ retrain_request.json si l'action est RETRAIN).
Les règles viennent de configs/monitoring.yaml (section action) : la première règle vraie l'emporte.
"""

import json
from datetime import date, timedelta

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.monitoring import journal
from credit_risk_ml.monitoring.operational import RELEASE_MANIFEST, load_config
from credit_risk_ml.monitoring.performance import DRIFT_REPORT

MATCHERS = {
    "drift": lambda expected, ctx: ctx["drift"] in expected,
    "labels": lambda expected, ctx: ctx["labels"] == expected,
    "performance": lambda expected, ctx: ctx["performance"] == expected,
    "previous_better": lambda expected, ctx: ctx["previous_better"] == expected,
}


def decide(context: dict, rules: list[dict], default: str) -> tuple[str, list[dict]]:
    """Renvoie (action, trace) ; la trace liste chaque règle testée et si elle correspond."""
    path, chosen = [], None
    for index, rule in enumerate(rules, start=1):
        matched = all(MATCHERS[key](value, context) for key, value in rule["when"].items())
        path.append({"rule": index, "when": rule["when"], "action": rule["action"], "matched": matched})
        if matched and chosen is None:
            chosen = rule["action"]
    return chosen or default, path


def build_retrain_request(action: dict, config: dict, manifest: dict) -> dict:
    return {
        "timestamp": journal.now_iso(), "status": "REQUESTED", "requested_by": config["owner"],
        "reason": action["justification"],
        "champion": {"version": manifest["version"], "candidate": manifest["candidate"]},
        "trigger": {"drift": action["signal_observed"]["drift_status"],
                    "drifted_features": action["signal_observed"]["drifted_features"],
                    "performance_violated_rules": action["signal_observed"]["violated_rules"]},
        "data_to_use": {
            "base": "data/raw/credit.csv (24 000 clients, jeu de test d'origine inchangé)",
            "feedback": "data/feedback/labels_week_2.csv : moitié des lignes pour entraîner",
            "holdout": "l'autre moitié, jamais vue à l'entraînement, pour mesurer l'amélioration",
            "split": config["retraining"]["feedback_split"],
        },
        "constraints": ["SEX et MARRIAGE restent exclus (décision D2)",
                        "le seuil est choisi sur la validation, jamais sur le test (D5)"],
        "gate": "configs/quality_gate.yaml : décision ACCEPT obligatoire sur le jeu de test d'origine",
        "success_criteria": config["retraining"]["success_criteria"],
        "next_steps": ["make feedback-split", "make retrain", "make register CANDIDATE=D ALIAS=challenger",
                       "make select", "make promote APPROVER=...", "make bundle && make docker-build",
                       "make verify-release"],
        "responsible": config["owner"],
    }


def main() -> None:
    config = load_config()
    settings = config["action"]
    folder = journal.monitoring_dir()
    drift = json.loads(DRIFT_REPORT.read_text(encoding="utf-8"))
    perf_path = folder / f"performance_{settings['batch']}.json"
    if not perf_path.exists():
        raise SystemExit("Performance absente : lancez make performance-week2")
    perf = json.loads(perf_path.read_text(encoding="utf-8"))
    manifest = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))
    incident = drift["incident"]

    labels_available = perf.get("labels_available_on") is not None
    previous = perf.get("previous")
    context = {"drift": incident["status"], "labels": labels_available,
               "performance": perf["assessment"]["status"] if labels_available else None,
               "previous_better": previous["better_than_champion"] if previous else None}
    action, path = decide(context, settings["rules"], settings["default"])

    champion = perf["champion"]
    metrics, test = champion["metrics"], champion["test_reference"]
    drift_line = (
        f"Dérive {incident['status']} sur {incident['drifted_count']}/{incident['tested']} variables : "
        f"{', '.join(incident['drifted_features'])}"
    )
    perf_line = (
        f"Performance week_2 : recall {metrics['recall']:.3f} (test {test['recall']:.3f}), précision "
        f"{metrics['precision']:.3f} (test {test['precision']:.3f}), coût par client "
        f"{metrics['cost_per_client']:.3f} (test {test['cost_per_client']:.3f}, "
        f"{perf['assessment']['cost_increase_vs_test']:+.1%})"
    )
    rate_line = (
        f"Le modèle prédit {metrics['predicted_positive_rate']:.1%} de défauts "
        f"(réalité : {perf['positive_rate_actual']:.1%})"
    )
    available = [
        drift_line,
        f"Contrôle négatif week_1 : {drift['negative_control']['status']}",
        perf_line,
        rate_line,
    ]
    if previous:
        available.append(f"Version précédente ({previous['candidate']}) : coût "
                         f"{previous['metrics']['cost_per_client']:.3f} sur ce lot, "
                         f"meilleure que le champion : {previous['better_than_champion']}")
    missing = [
        "Cause de la dérive non établie (changement de population, de produit ou d'environnement économique)",
        "Un seul lot étiqueté : pas de tendance sur plusieurs semaines",
        "Aucun intervalle de confiance sur l'écart de performance (3 000 lignes par lot)",
        "Labels du contrôle négatif reconstitués depuis le pool réservé, non fournis par l'amont",
    ]
    violated = perf["assessment"]["violated_rules"]
    reevaluation = None
    if labels_available:
        reevaluation = str(date.fromisoformat(perf["labels_available_on"])
                           + timedelta(days=settings["reevaluation_days"]))
    justification = (
        f"Dérive {incident['status']} sur {', '.join(incident['drifted_features']) or 'aucune variable'} et "
        f"performance {perf['assessment']['status']} (règles violées : {', '.join(violated) or 'aucune'}). "
        + ("La version précédente ne fait pas mieux sur ce lot, donc pas de rollback."
           if previous and not previous["better_than_champion"] else "")
    ).strip()
    report = {
        "timestamp": journal.now_iso(), "batch": settings["batch"], "action": action,
        "description": settings["descriptions"][action], "owner": config["owner"],
        "signal_observed": {"drift_status": incident["status"],
                            "drifted_features": incident["drifted_features"],
                            "performance_status": perf["assessment"]["status"],
                            "violated_rules": violated},
        "evidence_available": available, "evidence_missing": missing,
        "justification": justification, "decision_path": path,
        "reevaluate_when": (f"Au prochain lot étiqueté après l'action, ou au plus tard le {reevaluation} "
                            "(dates simulées)") if reevaluation else "Dès l'arrivée des labels",
        "simulated_dates": perf["simulated_dates"], "champion": {"version": manifest["version"],
                                                              "candidate": manifest["candidate"]},
        "sources": {"drift_report_sha256": sha256_file(DRIFT_REPORT),
                    "performance_sha256": sha256_file(perf_path),
                    "release_manifest_sha256": sha256_file(RELEASE_MANIFEST)},
    }
    (folder / "action.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"Action : {action} — {report['description']}")
    print(f"  Justification : {justification}")
    print(f"  À réévaluer : {report['reevaluate_when']}")
    if action == "RETRAIN":
        request = build_retrain_request(report, config, manifest)
        (folder / "retrain_request.json").write_text(
            json.dumps(request, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("  Demande de ré-entraînement écrite : reports/monitoring/retrain_request.json")


if __name__ == "__main__":
    main()
