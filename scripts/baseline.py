"""Métriques de la baseline "personne ne fait défaut" sur le test."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from credit_risk_ml.modeling.config import load_config
from credit_risk_ml.modeling.evaluate import metrics_at
from credit_risk_ml.modeling.prepare import prepare


def main() -> None:
    config = load_config("A")
    splits = prepare(pd.read_csv(config["data"]["path"]), config)
    result = metrics_at(
        splits.y_test, np.zeros(len(splits.y_test)), 0.5, config["business_costs"]
    )
    path = Path("quality_gates/baseline_metrics.json")
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
