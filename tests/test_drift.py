"""Détection de dérive : mesures, règle anti alert fatigue et scénarios week_1 / week_2."""

import numpy as np
import pandas as pd
import pytest

from credit_risk_ml.monitoring.drift import conclusion, evaluate, frequency_gap, psi, status_of
from credit_risk_ml.monitoring.operational import load_config

CONFIG = load_config()["drift"]
ALL_FEATURES = [name for names in CONFIG["features"].values() for name in names]


@pytest.fixture(scope="module")
def data():
    reference = pd.read_csv(CONFIG["reference"])
    return reference, pd.read_csv(CONFIG["batches"]["week_1"]), pd.read_csv(CONFIG["batches"]["week_2"])


def test_psi_de_deux_echantillons_identiques_est_nul():
    sample = pd.Series(np.random.default_rng(0).normal(size=5000))
    assert psi(sample, sample) == pytest.approx(0, abs=1e-9)


def test_psi_detecte_un_decalage_et_ignore_le_bruit():
    rng = np.random.default_rng(1)
    reference = pd.Series(rng.normal(size=20000))
    same_law = pd.Series(rng.normal(size=3000))
    shifted = pd.Series(rng.normal(loc=1.0, size=3000))
    assert psi(reference, same_law) < 0.05
    assert psi(reference, shifted) > CONFIG["measures"]["numeric"]["threshold"]


def test_valeur_jamais_vue_dans_une_variable_discrete_ne_casse_pas_le_calcul():
    reference = pd.Series([0, 1, 2, 3] * 500)
    batch = pd.Series([0, 1, 2, 7] * 100)  # 7 n'existe pas dans la référence
    value = psi(reference, batch)
    assert np.isfinite(value) and value > 0.2


def test_ecart_de_frequence_sur_une_modalite():
    reference = pd.Series([1] * 50 + [2] * 50)
    batch = pd.Series([1] * 70 + [2] * 30)
    assert frequency_gap(reference, batch) == pytest.approx(0.2)


def test_variables_surveillees_excluent_cible_identifiant_et_colonnes_sensibles():
    forbidden = {"default_next_month", "row_id", "SEX", "MARRIAGE"}
    assert not forbidden & set(ALL_FEATURES)
    grouped = {name for names in CONFIG["groups"].values() for name in names}
    assert grouped == set(ALL_FEATURES)  # chaque variable appartient à une famille


def test_toutes_les_variables_existent_dans_la_reference_et_les_lots(data):
    for frame in data:
        assert set(ALL_FEATURES) <= set(frame.columns)


def test_controle_negatif_week_1_ne_leve_pas_d_alerte(data):
    reference, week_1, _ = data
    result = evaluate(reference, week_1, CONFIG)
    assert result["summary"]["status"] != "ALERT"


def test_incident_week_2_retrouve_exactement_les_deux_variables_decalees(data):
    reference, _, week_2 = data
    summary = evaluate(reference, week_2, CONFIG)["summary"]
    assert summary["status"] == "ALERT"
    assert set(summary["drifted_features"]) == {"PAY_0", "LIMIT_BAL"}  # voir scripts/make_datasets.py


def test_une_seule_variable_en_derive_donne_watch_pas_alert(data):
    """Règle anti alert fatigue : un décalage isolé de PAY_0 ne déclenche pas l'alerte globale."""
    reference, week_1, _ = data
    isolated = week_1.assign(PAY_0=(week_1["PAY_0"] + 2).clip(upper=8))
    summary = evaluate(reference, isolated, CONFIG)["summary"]
    assert summary["drifted_features"] == ["PAY_0"]
    assert summary["status"] == "WATCH"


def test_statuts_selon_le_nombre_de_variables():
    assert [status_of(n, 2) for n in (0, 1, 2, 5)] == ["NO_DRIFT", "WATCH", "ALERT", "ALERT"]


def test_conclusion_rappelle_que_la_derive_ne_prouve_pas_une_baisse_de_performance(data):
    reference, week_1, week_2 = data
    text = conclusion(evaluate(reference, week_1, CONFIG), evaluate(reference, week_2, CONFIG))
    assert "ne prouve pas une baisse de performance" in text and "labels" in text
