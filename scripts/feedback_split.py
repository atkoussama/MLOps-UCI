"""Répartit les labels différés de la semaine 2 en trois parts disjointes.

  train      : ajoutée à l'entraînement du candidat D ;
  validation : ajoutée à la validation (choix du seuil de décision) ;
  holdout    : contrôle jamais vu à l'entraînement, pour mesurer l'amélioration réelle.

Usage : python -m scripts.feedback_split   (ou : make feedback-split)
"""

import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.monitoring.operational import load_config

TARGET = "default_next_month"


def split_feedback(frame: pd.DataFrame, settings: dict) -> dict[str, pd.DataFrame]:
    seed = settings["seed"]
    learn, holdout = train_test_split(
        frame, train_size=settings["train_share"], stratify=frame[TARGET], random_state=seed)
    train, validation = train_test_split(
        learn, test_size=settings["validation_share"], stratify=learn[TARGET], random_state=seed)
    return {"train": train, "validation": validation, "holdout": holdout}


def main() -> None:
    config = load_config()
    perf = config["performance"]["batches"]["week_2"]
    frame = pd.read_csv(perf["features"]).merge(pd.read_csv(perf["labels"]), on="row_id", how="left")
    if frame[TARGET].isna().any():
        raise SystemExit("Des lignes de week_2 n'ont pas de label")
    parts = split_feedback(frame, config["retraining"]["feedback_split"])
    summary = {}
    for name, part in parts.items():
        path = Path(config["retraining"]["files"][name])
        part.drop(columns=["label_date"], errors="ignore").to_csv(path, index=False)
        summary[name] = {"path": str(path), "rows": len(part),
                         "positive_rate": round(float(part[TARGET].mean()), 4),
                         "sha256": sha256_file(path)}
        print(f"{name:<10} {len(part):>5} lignes | défauts {part[TARGET].mean():.1%} | {path}")
    Path("data/feedback/feedback_split.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
