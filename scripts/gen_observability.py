"""Génère les règles d'alerte Prometheus et le tableau de bord Grafana.

Source unique de vérité : configs/monitoring.yaml (seuils et décisions) et le taux de défauts
prédits de référence du champion (reports/release_manifest.json).

Usage : python -m scripts.gen_observability   (ou : make observability-config)
"""

import json
from pathlib import Path

import yaml

from credit_risk_ml.monitoring.operational import load_config, reference_positive_rate

OUT = Path("observability")
ALERTS = OUT / "prometheus" / "alerts.yml"
DASHBOARD = OUT / "grafana" / "dashboards" / "credit-default.json"
DS = {"type": "prometheus", "uid": "prometheus"}

PREDICT = 'path=~"(/v1)?/predict"'
REQ = f"http_requests_total{{{PREDICT}}}"
RATE_ALL = f"sum(rate({REQ}[1m]))"


def ratio(status_matcher: str) -> str:
    errors = f'sum(rate(http_requests_total{{{PREDICT},status{status_matcher}}}[1m]))'
    return f"{errors} / {RATE_ALL}"


def ratio_or_zero(status_matcher: str) -> str:
    """Pour les panneaux : 0 % (ni « No data », ni NaN) quand il n'y a aucune requête ou erreur.

    `>= 0` écarte le NaN (0/0 sans trafic) ; `or vector(0)` remplace une série absente.
    """
    return f"(({ratio(status_matcher)}) >= 0) or vector(0)"


P95 = (
    "histogram_quantile(0.95, sum by (le) "
    f"(rate(http_request_duration_seconds_bucket{{{PREDICT}}}[1m])))"
)
P50 = P95.replace("0.95", "0.5")
POSITIVE_SHARE = 'sum(rate(predictions_total{prediction="1"}[1m])) / sum(rate(predictions_total[1m]))'


def build_alert_rules(config: dict, reference: float | None) -> dict:
    slo, decisions = config["service"]["slo"], config["decisions"]

    def rule(name, expr, severity, summary, decision, wait="30s"):
        return {"alert": name, "expr": expr, "for": wait,
                "labels": {"severity": severity},
                "annotations": {"summary": summary, "decision": decision}}

    rules = [
        rule("ApiDown", 'up{job="credit-api"} == 0', "critical",
             "L'API ne répond plus à Prometheus", decisions["availability"]),
        rule("ModelNotLoaded", "model_loaded == 0", "critical",
             "Aucun modèle chargé (/health répond 503)", decisions["rate_5xx"]),
        rule("PredictLatencyP95High", f"{P95} > {slo['p95_latency_ms'] / 1000}", "warning",
             f"Latence p95 au-dessus de {slo['p95_latency_ms']} ms", decisions["p95_latency_ms"]),
        rule("Error5xxRateHigh", f"{ratio('=~\"5..\"')} > {slo['max_rate_5xx']}", "critical",
             f"Plus de {slo['max_rate_5xx']:.0%} d'erreurs 5xx", decisions["rate_5xx"]),
        rule("InvalidInputRateHigh", f"{ratio('=\"422\"')} > {slo['max_invalid_input_rate']}",
             "warning", f"Plus de {slo['max_invalid_input_rate']:.0%} d'entrées refusées (422)",
             decisions["invalid_input_rate"]),
    ]
    if reference is not None:
        limit = config["model_output"]["max_positive_rate_shift"]
        rules.append(rule(
            "PositiveRateShift", f"abs({POSITIVE_SHARE} - {round(reference, 4)}) > {limit}",
            "warning", f"Taux de défauts prédits à plus de {limit:.0%} de la référence "
            f"({reference:.1%} sur le test)", decisions["positive_rate_shift"]))
    return {"groups": [{"name": "credit-default-slo", "interval": "5s", "rules": rules}]}


def panel(pid, title, kind, x, y, w, h, targets, unit="short", thresholds=None, mappings=None,
          line_threshold=False):
    steps = [{"color": "green", "value": None}] + [
        {"color": color, "value": value} for value, color in (thresholds or [])
    ]
    defaults = {"unit": unit, "thresholds": {"mode": "absolute", "steps": steps}, "mappings": mappings or []}
    if kind == "timeseries":
        defaults["custom"] = {"thresholdsStyle": {"mode": "line" if line_threshold else "off"}}
    return {
        "id": pid, "type": kind, "title": title, "datasource": DS,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": [{"refId": chr(65 + i), "expr": expr, "legendFormat": legend, "datasource": DS}
                    for i, (expr, legend) in enumerate(targets)],
        "fieldConfig": {"defaults": defaults, "overrides": []},
        "options": {"reduceOptions": {"calcs": ["lastNotNull"]}} if kind == "stat" else {},
    }


def build_dashboard(config: dict, reference: float | None) -> dict:
    slo = config["service"]["slo"]
    up_map = [{"type": "value", "options": {"1": {"text": "UP", "color": "green"},
                                            "0": {"text": "DOWN", "color": "red"}}}]
    loaded_map = [{"type": "value", "options": {"1": {"text": "CHARGÉ", "color": "green"},
                                                "0": {"text": "ABSENT", "color": "red"}}}]
    share_targets = [(POSITIVE_SHARE, "défauts prédits")]
    if reference is not None:
        share_targets.append((f"vector({round(reference, 4)})", "référence (jeu de test)"))
    panels = [
        panel(1, "API (up)", "stat", 0, 0, 4, 4, [('up{job="credit-api"}', "up")],
              thresholds=[(1, "green")], mappings=up_map),
        panel(2, "Modèle", "stat", 4, 0, 4, 4, [("model_loaded", "chargé")], mappings=loaded_map),
        panel(3, "Requêtes /predict par seconde", "stat", 8, 0, 4, 4, [(RATE_ALL, "req/s")],
              unit="reqps"),
        panel(4, "Latence p95", "stat", 12, 0, 6, 4, [(P95, "p95")], unit="s",
              thresholds=[(slo["p95_latency_ms"] / 1000, "red")]),
        panel(5, "Entrées refusées (422)", "stat", 18, 0, 6, 4, [(ratio_or_zero('="422"'), "422")],
              unit="percentunit", thresholds=[(slo["max_invalid_input_rate"], "red")]),
        panel(6, "Débit par statut HTTP", "timeseries", 0, 4, 12, 8,
              [(f"sum by (status) (rate({REQ}[1m]))", "{{status}}")], unit="reqps"),
        panel(7, "Latence p50 / p95", "timeseries", 12, 4, 12, 8,
              [(P50, "p50"), (P95, "p95")], unit="s",
              thresholds=[(slo["p95_latency_ms"] / 1000, "red")], line_threshold=True),
        panel(8, "Erreurs 5xx et entrées refusées", "timeseries", 0, 12, 12, 8,
              [(ratio_or_zero('=~"5.."'), "5xx"), (ratio_or_zero('="422"'), "422")],
              unit="percentunit",
              thresholds=[(slo["max_rate_5xx"], "red")], line_threshold=True),
        panel(9, "Part de défauts prédits", "timeseries", 12, 12, 12, 8, share_targets,
              unit="percentunit"),
    ]
    return {
        "uid": "credit-default", "title": "Risque de défaut : service et modèle",
        "tags": ["mlops", "credit-default"], "timezone": "browser", "schemaVersion": 39,
        "version": 1, "refresh": "5s", "time": {"from": "now-15m", "to": "now"},
        "editable": True, "panels": panels,
    }


def main() -> None:
    config, reference = load_config(), reference_positive_rate()
    ALERTS.write_text(
        "# Généré par scripts/gen_observability.py depuis configs/monitoring.yaml : ne pas éditer.\n"
        + yaml.safe_dump(build_alert_rules(config, reference), allow_unicode=True, sort_keys=False,
                         width=200),
        encoding="utf-8")
    DASHBOARD.write_text(
        json.dumps(build_dashboard(config, reference), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(f"Écrit : {ALERTS} et {DASHBOARD}")


if __name__ == "__main__":
    main()
