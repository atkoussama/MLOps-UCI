import importlib

import pytest


@pytest.mark.parametrize("name", ["data", "modeling", "api", "registry", "monitoring"])
def test_subpackage_importable(name):
    assert importlib.import_module(f"credit_risk_ml.{name}")
