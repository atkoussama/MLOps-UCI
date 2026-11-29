"""Étapes du pipeline DVC : prepare, train, evaluate (candidat A).

Usage : python -m credit_risk_ml.modeling.stages prepare|train|evaluate
"""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

from credit_risk_ml.modeling.config import load_config
from credit_risk_ml.modeling.evaluate import evaluate
from credit_risk_ml.modeling.prepare import Splits, prepare
from credit_risk_ml.modeling.train import train

PROCESSED = Path("data/processed")
MODEL = Path("models/model.joblib")
METRICS = Path("reports/metrics.json")


def run_prepare(config: dict) -> None:
    splits = prepare(pd.read_csv(config["data"]["path"]), config)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    target = config["data"]["target"]
    for name, x, y in [
        ("train", splits.x_train, splits.y_train),
        ("validation", splits.x_val, splits.y_val),
        ("test", splits.x_test, splits.y_test),
    ]:
        x.assign(**{target: y}).to_csv(PROCESSED / f"{name}.csv", index=False)


def load(name: str, config: dict) -> tuple[pd.DataFrame, pd.Series]:
    df = pd.read_csv(PROCESSED / f"{name}.csv")
    target = config["data"]["target"]
    return df.drop(columns=target), df[target]


def run_train(config: dict) -> None:
    pipeline = train(*load("train", config), config)
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(pipeline, MODEL)


def run_evaluate(config: dict) -> None:
    splits = Splits(
        *load("train", config), *load("validation", config), *load("test", config)
    )
    metrics, _ = evaluate(joblib.load(MODEL), splits, config)
    METRICS.parent.mkdir(exist_ok=True)
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")


STAGES = {"prepare": run_prepare, "train": run_train, "evaluate": run_evaluate}


if __name__ == "__main__":
    STAGES[sys.argv[1]](load_config("A"))
