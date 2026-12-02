"""Métriques opérationnelles recalculées depuis les journaux (jamais saisies à la main).

Usage : python -m credit_risk_ml.monitoring.operational --scenario stable
        (ou : make operational-metrics SCENARIO=stable)

Service  : volume, latence p50/p95/p99, taux de 5xx, disponibilité, taux d'entrées refusées.
Modèle   : taux de défauts prédits, comparé à celui du jeu de test du champion.
Chaque métrique est comparée à son seuil (configs/monitoring.yaml) : OK ou ALERT, avec la
décision associée.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from credit_risk_ml.monitoring import journal

CONFIG = Path("configs/monitoring.yaml")
RELEASE_MANIFEST = Path("reports/release_manifest.json")


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def reference_positive_rate() -> float | None:
    """Taux de défauts prédits sur le jeu de test du champion actuel (ou None si inconnu)."""
    if not RELEASE_MANIFEST.exists():
        return None
    candidate = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))["candidate"]
    test = json.loads(Path(f"candidates/{candidate}/metrics.json").read_text("utf-8"))["test"]
    total = test["tn"] + test["fp"] + test["fn"] + test["tp"]
    return (test["fp"] + test["tp"]) / total


def in_window(records: list[dict], start: str | None, end: str | None) -> list[dict]:
    return [
        r for r in records
        if (start is None or r["timestamp"] >= start) and (end is None or r["timestamp"] <= end)
    ]


def check(metric: str, value: float, limit: float, kind: str, decisions: dict) -> dict:
    """kind = "max" (value <= limit attendu) ou "min" (value >= limit attendu)."""
    passed = value <= limit if kind == "max" else value >= limit
    return {
        "metric": metric,
        "value": round(float(value), 4),
        "limit": limit,
        "rule": "<=" if kind == "max" else ">=",
        "status": "OK" if passed else "ALERT",
        "decision": None if passed else decisions[metric],
    }


def compute(events: list[dict], predictions: list[dict], config: dict,
            reference_rate: float | None, batch_size: int | None = None) -> dict:
    paths = set(config["service"]["predict_paths"])
    served = [e for e in events if e["path"] in paths]
    if not served:
        raise ValueError("aucune requête de prédiction dans la fenêtre : lancez make simulate-*")
    count = len(served)
    latencies = [e["latency_ms"] for e in served]
    rate_5xx = sum(1 for e in served if e["status_code"] >= 500) / count
    invalid_rate = sum(1 for e in served if e["status_code"] == 422) / count
    slo, decisions = config["service"]["slo"], config["decisions"]

    metrics = {
        "requests": count,
        "batch_size": batch_size,
        "latency_p50_ms": round(float(np.percentile(latencies, 50)), 2),
        "latency_p95_ms": round(float(np.percentile(latencies, 95)), 2),
        "latency_p99_ms": round(float(np.percentile(latencies, 99)), 2),
        "rate_5xx": round(rate_5xx, 4),
        "availability": round(1 - rate_5xx, 4),
        "invalid_input_rate": round(invalid_rate, 4),
        "predictions": len(predictions),
    }
    checks = [
        check("p95_latency_ms", metrics["latency_p95_ms"], slo["p95_latency_ms"], "max", decisions),
        check("rate_5xx", rate_5xx, slo["max_rate_5xx"], "max", decisions),
        check("availability", metrics["availability"], slo["min_availability"], "min", decisions),
        check("invalid_input_rate", invalid_rate, slo["max_invalid_input_rate"], "max", decisions),
    ]
    if predictions:
        positive_rate = sum(p["prediction"] for p in predictions) / len(predictions)
        metrics["positive_rate"] = round(positive_rate, 4)
        metrics["mean_probability"] = round(float(np.mean([p["probability"] for p in predictions])), 4)
        if reference_rate is not None:
            shift = abs(positive_rate - reference_rate)
            metrics["reference_positive_rate"] = round(reference_rate, 4)
            metrics["positive_rate_shift"] = round(shift, 4)
            limit = config["model_output"]["max_positive_rate_shift"]
            checks.append(check("positive_rate_shift", shift, limit, "max", decisions))
    alerts = [c for c in checks if c["status"] == "ALERT"]
    return {
        "status": "ALERT" if alerts else "OK",
        "metrics": metrics,
        "checks": checks,
        "decisions": [{"metric": c["metric"], "action": c["decision"]} for c in alerts],
    }


def find_run(scenario: str) -> dict:
    runs = [r for r in journal.read(journal.RUNS) if r["scenario"] == scenario]
    if not runs:
        raise SystemExit(f"Aucune simulation « {scenario} » : lancez make simulate-{scenario}")
    return runs[-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", default="")
    args = parser.parse_args()
    config = load_config()
    start = end = batch = None
    if args.scenario:
        run = find_run(args.scenario)
        start, end, batch = run["started_at"], run["ended_at"], run["sent"]
    events = in_window(journal.read(journal.HTTP_EVENTS), start, end)
    predictions = in_window(journal.read(journal.PREDICTIONS), start, end)
    try:
        result = compute(events, predictions, config, reference_positive_rate(), batch)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    report = {
        "timestamp": journal.now_iso(),
        "scenario": args.scenario or "all",
        "window": {"start": start, "end": end},
        "owner": config["owner"],
        "review_frequency": config["review_frequency"],
        **result,
    }
    folder = journal.monitoring_dir()
    names = ["operational_metrics.json"] + (
        [f"operational_metrics_{args.scenario}.json"] if args.scenario else []
    )
    for name in names:
        (folder / name).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf-8")
    metrics = result["metrics"]
    print(f"[{report['scenario']}] statut {result['status']} | {metrics['requests']} requêtes | "
          f"p95 {metrics['latency_p95_ms']} ms | 5xx {metrics['rate_5xx']:.2%} | "
          f"refusées {metrics['invalid_input_rate']:.2%} | défauts prédits "
          f"{metrics.get('positive_rate', float('nan')):.2%}")
    for decision in result["decisions"]:
        print(f"  ALERT {decision['metric']} -> {decision['action']}")


if __name__ == "__main__":
    main()
