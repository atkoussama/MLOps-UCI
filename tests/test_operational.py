"""Métriques opérationnelles : seuils, alertes et décisions associées."""

import pytest

from credit_risk_ml.monitoring.operational import compute, in_window, load_config

CONFIG = load_config()


def event(status=200, latency=20.0, path="/predict", ts="2026-12-01T10:00:00.000+00:00"):
    return {"timestamp": ts, "path": path, "status_code": status, "latency_ms": latency}


def prediction(positive=0, probability=0.3):
    return {"timestamp": "2026-12-01T10:00:00.000+00:00", "prediction": positive,
            "probability": probability}


def test_trafic_stable_donne_statut_ok():
    events = [event(latency=10 + i % 5) for i in range(100)]
    preds = [prediction(positive=int(i < 38)) for i in range(100)]
    result = compute(events, preds, CONFIG, reference_rate=0.38, batch_size=100)
    assert result["status"] == "OK" and result["decisions"] == []
    assert result["metrics"]["availability"] == 1.0


def test_trafic_degrade_leve_des_alertes_avec_decisions():
    events = [event(status=422 if i % 4 == 0 else 200, latency=250.0) for i in range(100)]
    result = compute(events, [prediction(positive=1)] * 50, CONFIG, reference_rate=0.38)
    alerts = {c["metric"] for c in result["checks"] if c["status"] == "ALERT"}
    assert {"invalid_input_rate", "p95_latency_ms", "positive_rate_shift"} <= alerts
    assert result["status"] == "ALERT"
    assert all(d["action"] for d in result["decisions"])


def test_erreurs_5xx_font_baisser_la_disponibilite():
    events = [event(status=500 if i < 5 else 200) for i in range(100)]
    result = compute(events, [], CONFIG, reference_rate=None)
    by_metric = {c["metric"]: c for c in result["checks"]}
    assert by_metric["rate_5xx"]["status"] == "ALERT"
    assert by_metric["availability"]["status"] == "ALERT"
    assert result["metrics"]["availability"] == pytest.approx(0.95)


def test_sondes_et_autres_chemins_sont_ignores_des_metriques():
    events = [event(path="/model-info", status=500)] + [event() for _ in range(10)]
    assert compute(events, [], CONFIG, None)["metrics"]["rate_5xx"] == 0


def test_aucune_requete_est_une_erreur_explicite():
    with pytest.raises(ValueError, match="aucune requête"):
        compute([], [], CONFIG, None)


def test_fenetre_de_temps_isole_un_scenario():
    records = [event(ts="2026-12-01T09:00:00.000+00:00"), event(ts="2026-12-01T10:30:00.000+00:00")]
    kept = in_window(records, "2026-12-01T10:00:00.000+00:00", "2026-12-01T11:00:00.000+00:00")
    assert len(kept) == 1
