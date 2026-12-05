"""Journaux de prédictions et d'événements HTTP : ce qui est écrit, et ce qui ne l'est jamais."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from credit_risk_ml.api.app import create_app
from credit_risk_ml.monitoring import journal

EXAMPLE = json.loads(Path("contracts/example_request.json").read_text())


class StubModel:
    def __init__(self):
        self.version = "1"
        self.threshold = 0.22
        self.tags = {"run_id": "test-run", "data_sha256": "abc", "gate_decision": "ACCEPT"}

    def probability(self, features: dict) -> float:
        return 0.5


@pytest.fixture
def client():
    with TestClient(create_app(loader=StubModel)) as test_client:
        yield test_client


def lines(name: str) -> list[dict]:
    return journal.read(name)


def test_prediction_valide_ecrit_une_ligne_dans_chaque_journal(client):
    assert client.post("/predict", json=EXAMPLE).status_code == 200
    predictions, events = lines(journal.PREDICTIONS), lines(journal.HTTP_EVENTS)
    assert len(predictions) == 1 and len(events) == 1
    assert predictions[0]["row_id"] == EXAMPLE["row_id"]
    assert predictions[0]["model_version"] == "1" and "LIMIT_BAL" in predictions[0]["features"]
    assert events[0]["status_code"] == 200 and events[0]["input_valid"] is True


def test_entree_refusee_422_n_ecrit_aucune_prediction(client):
    """3 requêtes valides + 1 invalide : 3 lignes de prédiction mais 4 événements HTTP."""
    for _ in range(3):
        client.post("/predict", json=EXAMPLE)
    bad = {**EXAMPLE, "AGE": 5}
    assert client.post("/predict", json=bad).status_code == 422
    assert len(lines(journal.PREDICTIONS)) == 3
    events = lines(journal.HTTP_EVENTS)
    assert len(events) == 4
    assert events[-1]["status_code"] == 422 and events[-1]["input_valid"] is False


def test_sondes_et_verifications_ne_sont_pas_journalisees(client):
    for path in ("/health", "/metrics", "/model-info"):
        client.get(path)
    assert lines(journal.HTTP_EVENTS) == []


def test_journal_inaccessible_ne_casse_pas_le_service(client, tmp_path, monkeypatch):
    blocker = tmp_path / "fichier"
    blocker.write_text("pas un dossier")
    monkeypatch.setenv("MONITORING_DIR", str(blocker / "sous-dossier"))
    assert client.post("/predict", json=EXAMPLE).status_code == 200
