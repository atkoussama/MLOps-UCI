"""La vérification de release détecte un service qui ne sert pas le champion annoncé."""

from credit_risk_ml.registry.verify import compare

MANIFEST = {
    "version": "2",
    "training_run_id": "run-b",
    "data_sha256": "d" * 64,
    "quality_gate": "ACCEPT",
    "decision_threshold": "0.18",
}
INFO = {"version": "2", "run_id": "run-b", "data_sha256": "d" * 64,
        "gate_decision": "ACCEPT", "decision_threshold": 0.18}


def test_service_conforme_au_manifeste():
    assert all(check["passed"] for check in compare(INFO, MANIFEST))


def test_mauvaise_version_servie_est_detectee():
    failed = [c for c in compare({**INFO, "version": "1"}, MANIFEST) if not c["passed"]]
    assert [c["field"] for c in failed] == ["version"]
    assert failed[0]["expected"] == "2" and failed[0]["served"] == "1"


def test_seuil_different_est_detecte():
    failed = [c for c in compare({**INFO, "decision_threshold": 0.22}, MANIFEST) if not c["passed"]]
    assert [c["field"] for c in failed] == ["decision_threshold"]
