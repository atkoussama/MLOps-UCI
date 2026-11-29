import json

import pandas as pd
import pytest
import yaml

from credit_risk_ml.data import validate as validation
from credit_risk_ml.modeling.config import load_config
from credit_risk_ml.modeling.evaluate import evaluate
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.modeling.quality_gate import decide
from credit_risk_ml.modeling.train import train

RULES = yaml.safe_load(validation.RULES_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def data():
    return pd.read_csv(validation.DEFAULT_DATA)


def test_expected_columns_are_present(data):
    assert set(validation.build_schema().columns) == set(data.columns)


@pytest.mark.parametrize("column,value", [("SEX", 7), ("AGE", -5), ("EDUCATION", 9)])
def test_out_of_domain_value_is_refused(data, column, value):
    broken = data.copy()
    broken.loc[broken.index[0], column] = value
    report = validation.validate(broken, RULES)
    assert report["status"] == "FAILED"
    assert column in {error["column"] for error in report["errors"]}


def test_valid_data_produces_a_passing_report(tmp_path):
    out = tmp_path / "report.json"
    assert validation.main(["--out", str(out)]) == 0
    assert json.loads(out.read_text())["status"] == "PASSED"


@pytest.mark.parametrize("name", ["invalid_schema", "invalid_values"])
def test_invalid_files_are_rejected(tmp_path, name):
    out = tmp_path / "report.json"
    assert validation.main(["--data", f"data/external/{name}.csv", "--out", str(out)]) == 1
    assert json.loads(out.read_text())["checks"]["schema"] is False


def test_expected_metrics_are_present(data):
    config = load_config("A")
    splits = prepare(data, config)
    metrics, probabilities = evaluate(
        train(splits.x_train, splits.y_train, config), splits, config
    )
    assert {"recall", "precision", "f1", "cost_per_client"} <= set(metrics["test"])
    assert len(probabilities) == len(splits.x_test)


def test_gate_evaluates_every_rule():
    rules = {"min_recall": 0.6, "min_f1": 0.4, "max_cost_per_client": 0.7}
    good = {"recall": 0.65, "precision": 0.4, "f1": 0.47, "cost_per_client": 0.6}
    bad = {"recall": 0.1, "precision": 0.4, "f1": 0.1, "cost_per_client": 0.9}
    accepted = decide(good, {"f1": 0.0}, rules)
    rejected = decide(bad, {"f1": 0.0}, rules)
    assert accepted["decision"] == "ACCEPT" and accepted["reasons"] == []
    assert rejected["decision"] == "REJECT"
    assert len(rejected["checks"]) == len(rejected["reasons"]) == 3
