import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from credit_risk_ml.api.app import create_app
from credit_risk_ml.api.model import LoadedModel
from credit_risk_ml.modeling.config import load_config
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.modeling.train import train

EXAMPLE = json.loads(Path("contracts/example_request.json").read_text())
TAGS = {"run_id": "test-run", "data_sha256": "abc", "gate_decision": "ACCEPT"}


@pytest.fixture(scope="module")
def client():
    config = load_config("A")
    splits = prepare(pd.read_csv(config["data"]["path"]), config)
    model = LoadedModel(train(splits.x_train, splits.y_train, config), "1", TAGS, 0.22)
    with TestClient(create_app(loader=lambda: model)) as test_client:
        yield test_client


def broken_loader():
    raise ValueError("modèle refusé")


def test_health_ok_and_unavailable(client):
    assert client.get("/health").status_code == 200
    with TestClient(create_app(loader=broken_loader)) as empty:
        assert empty.get("/health").status_code == 503
        response = empty.post("/predict", json=EXAMPLE)
        assert response.status_code == 503
        assert response.json()["code"] == "model_unavailable"


@pytest.mark.parametrize("prefix", ["", "/v1"])
def test_nominal_prediction(client, prefix):
    body = client.post(f"{prefix}/predict", json=EXAMPLE).json()
    assert 0 <= body["probability"] <= 1
    assert body["prediction"] == int(body["probability"] >= 0.22)
    assert body["row_id"] == 1 and body["model"]["version"] == "1"


@pytest.mark.parametrize(
    "payload",
    [
        {**EXAMPLE, "SEX": 1},
        {**EXAMPLE, "AGE": 12},
        {k: v for k, v in EXAMPLE.items() if k != "PAY_0"},
    ],
    ids=["champ_inconnu", "hors_domaine", "champ_manquant"],
)
def test_invalid_input_is_refused(client, payload):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert set(response.json()) == {"code", "message", "details"}
    assert response.headers["X-Request-ID"]


def test_request_id_is_propagated(client):
    response = client.get("/health", headers={"X-Request-ID": "demo-123"})
    assert response.headers["X-Request-ID"] == "demo-123"


def test_model_info_and_metrics(client):
    assert client.get("/model-info").json()["run_id"] == "test-run"
    assert "model_loaded 1.0" in client.get("/metrics").text


def test_openapi_contract_is_up_to_date(client):
    contract = Path("contracts/openapi.json")
    assert contract.exists(), "lancez 'make openapi'"
    assert json.loads(contract.read_text(encoding="utf-8")) == client.app.openapi()
