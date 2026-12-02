"""Vérifie que la stack d'observabilité est vivante et cohérente.

Contrôles : Prometheus prêt, cible credit-api UP, modèle chargé, règles d'alerte chargées,
Grafana prêt, tableau de bord provisionné. Écrit reports/monitoring/observability_check.json.
Usage : python -m scripts.check_observability   (ou : make observability-check)
"""

import base64
import json
import urllib.parse
import urllib.request
from pathlib import Path

from credit_risk_ml.monitoring import journal

PROMETHEUS = "http://127.0.0.1:9090"
GRAFANA = "http://127.0.0.1:3000"
ENV_FILE = Path("observability/.env")
EXPECTED_RULES = {"ApiDown", "ModelNotLoaded", "PredictLatencyP95High", "Error5xxRateHigh",
                  "InvalidInputRateHigh", "PositiveRateShift"}


def get_json(url: str, headers: dict | None = None):
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def grafana_password() -> str:
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("GRAFANA_ADMIN_PASSWORD="):
            return line.split("=", 1)[1].strip()
    raise ValueError("GRAFANA_ADMIN_PASSWORD absent de observability/.env")


def check_prometheus_ready():
    with urllib.request.urlopen(f"{PROMETHEUS}/-/ready", timeout=10) as response:
        return response.status == 200, "Prometheus prêt"


def check_target_up():
    targets = get_json(f"{PROMETHEUS}/api/v1/targets")["data"]["activeTargets"]
    states = {t["labels"]["job"]: t["health"] for t in targets}
    return states.get("credit-api") == "up", f"cible credit-api : {states.get('credit-api')}"


def check_model_loaded():
    query = urllib.parse.urlencode({"query": "model_loaded"})
    result = get_json(f"{PROMETHEUS}/api/v1/query?{query}")["data"]["result"]
    value = result[0]["value"][1] if result else None
    return value == "1", f"model_loaded = {value}"


def check_rules_loaded():
    groups = get_json(f"{PROMETHEUS}/api/v1/rules")["data"]["groups"]
    names = {rule["name"] for group in groups for rule in group["rules"]}
    missing = sorted(EXPECTED_RULES - names)
    return not missing, f"{len(names)} règles chargées" + (f", manquantes : {missing}" if missing else "")


def check_grafana_ready():
    health = get_json(f"{GRAFANA}/api/health")
    return health.get("database") == "ok", f"Grafana : base {health.get('database')}"


def check_dashboard():
    token = base64.b64encode(f"admin:{grafana_password()}".encode()).decode()
    found = get_json(f"{GRAFANA}/api/search?query=Risque", {"Authorization": f"Basic {token}"})
    uids = [item["uid"] for item in found]
    return "credit-default" in uids, f"tableaux de bord trouvés : {uids}"


CHECKS = [("prometheus_pret", check_prometheus_ready), ("cible_api_up", check_target_up),
          ("modele_charge", check_model_loaded), ("regles_alerte", check_rules_loaded),
          ("grafana_pret", check_grafana_ready), ("dashboard_provisionne", check_dashboard)]


def main() -> None:
    results = []
    for name, check in CHECKS:
        try:
            passed, detail = check()
        except (OSError, ValueError, KeyError) as exc:
            passed, detail = False, f"{type(exc).__name__} : {exc}"
        results.append({"check": name, "passed": bool(passed), "detail": detail})
        print(f"  [{'ok ' if passed else 'ÉCHEC'}] {name} : {detail}")
    status = "OK" if all(r["passed"] for r in results) else "FAILED"
    folder = journal.monitoring_dir()
    folder.mkdir(parents=True, exist_ok=True)
    report = {"timestamp": journal.now_iso(), "status": status, "checks": results}
    (folder / "observability_check.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Observabilité : {status}")
    raise SystemExit(0 if status == "OK" else 1)


if __name__ == "__main__":
    main()
