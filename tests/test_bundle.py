import pytest

from credit_risk_ml.api.model import load_bundle
from credit_risk_ml.registry.bundle import build_reference


def test_reference_bundle_is_loadable(tmp_path):
    build_reference(tmp_path)
    model = load_bundle(tmp_path)
    assert model.version == "reference-A" and model.threshold == 0.22


def test_tampered_model_is_refused(tmp_path):
    build_reference(tmp_path)
    with (tmp_path / "model.joblib").open("ab") as file:
        file.write(b"x")
    with pytest.raises(ValueError):
        load_bundle(tmp_path)
