import pandas as pd

from credit_risk_ml.modeling.config import load_config
from credit_risk_ml.modeling.evaluate import select_threshold
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.modeling.train import fit_rows, train


def test_no_leakage_between_splits():
    config = load_config("A")
    splits = prepare(pd.read_csv(config["data"]["path"]), config)
    train_ids, val_ids, test_ids = (
        set(x.index) for x in (splits.x_train, splits.x_val, splits.x_test)
    )
    assert not (train_ids & val_ids or train_ids & test_ids or val_ids & test_ids)
    assert not set(config["excluded"]) & set(splits.x_train.columns)
    assert fit_rows(train(splits.x_train, splits.y_train, config)) == len(splits.x_train)


def test_threshold_follows_costs():
    y, proba = [0, 0, 0, 1], [0.1, 0.2, 0.4, 0.3]
    missed_costly = select_threshold(y, proba, {"false_negative": 5, "false_positive": 1}, 0.01)
    alert_costly = select_threshold(y, proba, {"false_negative": 1, "false_positive": 5}, 0.01)
    assert missed_costly <= 0.3 < alert_costly
