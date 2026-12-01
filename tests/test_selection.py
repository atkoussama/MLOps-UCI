"""Tests de la politique de release : éligibilité puis comparaison (sans serveur MLflow)."""

import pytest

from credit_risk_ml.registry.selection import candidate_metrics, decide, eligibility, load_policy


def profile(candidate: str, **overrides) -> dict:
    metrics = candidate_metrics(candidate)
    base = {
        "candidate": candidate,
        "model_sha256": f"sha-{candidate}",
        "gate_decision": "ACCEPT",
        "precision": metrics["precision"],
        "recall": metrics["recall"],
        "f1": metrics["f1"],
        "cost_per_client": metrics["cost_per_client"],
        "latency_p95_ms": 10.0,
    }
    return {**base, **overrides}


@pytest.fixture(scope="module")
def policy():
    return load_policy()


def test_b_est_eligible_et_promu_face_a(policy):
    result = decide(profile("A"), profile("B"), policy)
    assert result["decision"] == "PROMOTE"
    assert result["cost_gain"] >= policy["promotion"]["minimum_cost_gain"]


def test_eligible_ne_veut_pas_dire_promu(policy):
    """A est éligible, mais face au champion B il n'apporte aucun gain : KEEP_CHAMPION."""
    assert all(c["passed"] for c in eligibility(profile("A"), policy["eligibility"]))
    result = decide(profile("B"), profile("A"), policy)
    assert result["decision"] == "KEEP_CHAMPION"
    assert any("gain de coût insuffisant" in reason for reason in result["reasons"])


def test_candidat_c_non_eligible(policy):
    result = decide(profile("A"), profile("C", gate_decision="REJECT"), policy)
    assert result["decision"] == "NOT_ELIGIBLE"
    failed = {c["rule"] for c in result["checks"] if not c["passed"]}
    assert {"gate_accept", "min_recall", "max_cost_per_client"} <= failed


def test_latence_trop_elevee_rend_non_eligible(policy):
    slow = profile("B", latency_p95_ms=policy["eligibility"]["max_latency_p95_ms"] + 1)
    assert decide(profile("A"), slow, policy)["decision"] == "NOT_ELIGIBLE"


def test_recall_degrade_bloque_la_promotion(policy):
    """Un challenger moins coûteux mais qui perd du recall n'est pas promu."""
    cheaper_but_less_recall = profile("A", cost_per_client=0.40)  # recall 0.646 < 0.697 de B
    result = decide(profile("B"), cheaper_but_less_recall, policy)
    assert result["decision"] == "KEEP_CHAMPION"
    assert any("recall dégradé" in reason for reason in result["reasons"])


def test_meme_modele_jamais_promu(policy):
    same = profile("A")
    assert decide(same, dict(same), policy)["decision"] == "KEEP_CHAMPION"
