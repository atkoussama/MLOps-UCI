"""La stack d'observabilité est générée depuis la configuration et reste séparée de l'API."""

import json
from pathlib import Path

import yaml

from credit_risk_ml.monitoring.operational import load_config, reference_positive_rate
from scripts.gen_observability import ALERTS, DASHBOARD, build_alert_rules, build_dashboard

COMPOSE = yaml.safe_load(Path("observability/docker-compose.yml").read_text(encoding="utf-8"))
DATASOURCE = yaml.safe_load(
    Path("observability/grafana/provisioning/datasources/prometheus.yml").read_text("utf-8")
)["datasources"][0]


def test_regles_et_dashboard_sont_a_jour_avec_la_configuration():
    """Si monitoring.yaml ou le champion change : relancer make observability-config."""
    config, reference = load_config(), reference_positive_rate()
    assert yaml.safe_load(ALERTS.read_text("utf-8")) == build_alert_rules(config, reference)
    assert json.loads(DASHBOARD.read_text("utf-8")) == build_dashboard(config, reference)


def test_seuils_d_alerte_viennent_de_monitoring_yaml():
    config = load_config()
    slo = config["service"]["slo"]
    rules = {r["alert"]: r for r in build_alert_rules(config, 0.38)["groups"][0]["rules"]}
    assert rules["PredictLatencyP95High"]["expr"].endswith(f"> {slo['p95_latency_ms'] / 1000}")
    assert rules["Error5xxRateHigh"]["expr"].endswith(f"> {slo['max_rate_5xx']}")
    assert rules["InvalidInputRateHigh"]["expr"].endswith(f"> {slo['max_invalid_input_rate']}")
    assert all(r["annotations"]["decision"] for r in rules.values())


def test_compose_separe_trois_services_exposes_en_local_seulement():
    assert set(COMPOSE["services"]) == {"api", "prometheus", "grafana"}
    for service in COMPOSE["services"].values():
        assert all(port.startswith("127.0.0.1:") for port in service["ports"])
        assert not service["image"].endswith(":latest") and ":" in service["image"]


def test_mot_de_passe_grafana_jamais_ecrit_dans_les_fichiers():
    password = COMPOSE["services"]["grafana"]["environment"]["GF_SECURITY_ADMIN_PASSWORD"]
    assert password.startswith("${GRAFANA_ADMIN_PASSWORD")
    assert ":?" in password  # variable obligatoire : sans .env, le démarrage échoue
    assert ".env" in Path(".gitignore").read_text(encoding="utf-8").split()


def test_image_de_l_api_ne_contient_ni_prometheus_ni_grafana():
    dockerfile = Path("Dockerfile").read_text(encoding="utf-8").lower()
    assert "prometheus" not in dockerfile and "grafana" not in dockerfile


def test_dashboard_utilise_la_source_de_donnees_provisionnee():
    dashboard = json.loads(DASHBOARD.read_text("utf-8"))
    ids = [panel["id"] for panel in dashboard["panels"]]
    assert len(ids) == len(set(ids)) >= 8
    for panel in dashboard["panels"]:
        assert panel["datasource"]["uid"] == DATASOURCE["uid"]
        assert all(t["datasource"]["uid"] == DATASOURCE["uid"] for t in panel["targets"])
