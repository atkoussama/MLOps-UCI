"""Sélection : le challenger est-il éligible, et vaut-il mieux que le champion ?

Usage : python -m credit_risk_ml.registry.selection   (ou : make select)

Deux étapes, dans cet ordre :
  1. ÉLIGIBILITÉ : le challenger respecte-t-il les seuils absolus de la politique ?
  2. COMPARAISON : réduit-il assez le coût par client, sans perdre en recall ?
Un challenger éligible n'est donc PAS automatiquement promu.
Décisions possibles : PROMOTE, KEEP_CHAMPION, NOT_ELIGIBLE.
"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.modeling.tracking import check_server
from credit_risk_ml.registry.common import MODEL_NAME, tracking_uri
from credit_risk_ml.registry.release_log import write_report

POLICY = Path("configs/promotion_policy.yaml")
LATENCY_SOURCE = Path("data/production/week_1.csv")


def load_policy(path: Path = POLICY) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def candidate_metrics(candidate: str) -> dict:
    """Métriques sur le jeu de test, issues des preuves versionnées du candidat."""
    data = json.loads((Path("candidates") / candidate / "metrics.json").read_text("utf-8"))
    return data["test"]


def measure_latency(pipeline, rows: int = 60) -> dict:
    """Latence d'une prédiction unitaire (ms), sur des lignes de la semaine 1."""
    columns = list(pipeline.feature_names_in_)
    sample = pd.read_csv(LATENCY_SOURCE)[columns].head(rows).to_dict("records")
    pipeline.predict_proba(pd.DataFrame([sample[0]])[columns])  # échauffement
    timings = []
    for row in sample:
        start = time.perf_counter()
        pipeline.predict_proba(pd.DataFrame([row])[columns])
        timings.append((time.perf_counter() - start) * 1000)
    return {
        "latency_p50_ms": round(float(np.percentile(timings, 50)), 2),
        "latency_p95_ms": round(float(np.percentile(timings, 95)), 2),
    }


def eligibility(profile: dict, rules: dict) -> list[dict]:
    """Liste de contrôles {rule, limit, value, passed} ; aucun n'est codé en dur."""
    checks = []

    def add(rule: str, limit, value, passed: bool) -> None:
        checks.append({"rule": rule, "limit": limit, "value": value, "passed": bool(passed)})

    if rules.get("require_gate_accept"):
        add("gate_accept", "ACCEPT", profile["gate_decision"], profile["gate_decision"] == "ACCEPT")
    if "min_recall" in rules:
        add("min_recall", rules["min_recall"], profile["recall"], profile["recall"] >= rules["min_recall"])
    if "min_f1" in rules:
        add("min_f1", rules["min_f1"], profile["f1"], profile["f1"] >= rules["min_f1"])
    if "max_cost_per_client" in rules:
        limit = rules["max_cost_per_client"]
        add("max_cost_per_client", limit, profile["cost_per_client"], profile["cost_per_client"] <= limit)
    if "max_latency_p95_ms" in rules and profile.get("latency_p95_ms") is not None:
        limit = rules["max_latency_p95_ms"]
        add("max_latency_p95_ms", limit, profile["latency_p95_ms"], profile["latency_p95_ms"] <= limit)
    return checks


def decide(champion: dict, challenger: dict, policy: dict) -> dict:
    """Éligibilité d'abord, comparaison ensuite. Fonction pure (testable sans MLflow)."""
    checks = eligibility(challenger, policy["eligibility"])
    cost_gain = round(champion["cost_per_client"] - challenger["cost_per_client"], 4)
    recall_gain = round(challenger["recall"] - champion["recall"], 4)
    gains = {"cost_gain": cost_gain, "recall_gain": recall_gain}
    failed = [c for c in checks if not c["passed"]]
    if failed:
        reasons = [f"{c['rule']} violée : {c['value']} (limite {c['limit']})" for c in failed]
        return {"decision": "NOT_ELIGIBLE", "reasons": reasons, "checks": checks, **gains}

    promotion = policy["promotion"]
    reasons = []
    if challenger["model_sha256"] == champion["model_sha256"]:
        reasons.append("le challenger est le même modèle que le champion")
    if cost_gain < promotion["minimum_cost_gain"]:
        reasons.append(
            f"gain de coût insuffisant : {cost_gain} (minimum {promotion['minimum_cost_gain']})"
        )
    if recall_gain < promotion["minimum_recall_gain"]:
        reasons.append(
            f"recall dégradé : {recall_gain} (minimum {promotion['minimum_recall_gain']})"
        )
    if reasons:
        return {"decision": "KEEP_CHAMPION", "reasons": reasons, "checks": checks, **gains}
    reasons = [
        f"gain de coût {cost_gain} >= {promotion['minimum_cost_gain']}",
        f"variation de recall {recall_gain} >= {promotion['minimum_recall_gain']}",
    ]
    return {"decision": "PROMOTE", "reasons": reasons, "checks": checks, **gains}


def build_profile(client, version, measure: bool = True) -> dict:
    tags = dict(version.tags)
    profile = {
        "version": str(version.version),
        "candidate": tags["candidate"],
        "model_sha256": tags["model_sha256"],
        "gate_decision": tags["gate_decision"],
        **{k: candidate_metrics(tags["candidate"])[k] for k in ("precision", "recall", "f1")},
        "cost_per_client": candidate_metrics(tags["candidate"])["cost_per_client"],
    }
    if measure:
        import mlflow.sklearn

        pipeline = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version.version}")
        profile.update(measure_latency(pipeline))
    return profile


def main() -> None:
    import mlflow
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    policy = load_policy()
    aliases = policy["aliases"]
    check_server(tracking_uri())
    mlflow.set_tracking_uri(tracking_uri())
    client = MlflowClient()
    try:
        champion_v = client.get_model_version_by_alias(MODEL_NAME, aliases["champion"])
        challenger_v = client.get_model_version_by_alias(MODEL_NAME, aliases["challenger"])
    except MlflowException as exc:
        raise SystemExit(
            "Il faut un champion ET un challenger (make register CANDIDATE=B ALIAS=challenger)"
        ) from exc

    champion = build_profile(client, champion_v)
    challenger = build_profile(client, challenger_v)
    result = decide(champion, challenger, policy)
    write_report(
        "model_selection",
        {
            "model_name": MODEL_NAME,
            "policy_sha256": sha256_file(POLICY),
            "champion": champion,
            "challenger": challenger,
            **result,
        },
    )
    print(
        f"Décision : {result['decision']} | champion v{champion['version']} "
        f"({champion['candidate']}) vs challenger v{challenger['version']} ({challenger['candidate']})"
    )
    for reason in result["reasons"]:
        print(f"  - {reason}")


if __name__ == "__main__":
    main()
