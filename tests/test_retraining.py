"""Boucle de ré-entraînement : parts disjointes, test inchangé, verdict explicite."""

import pandas as pd
import pytest

from credit_risk_ml.modeling.config import load_config as load_train_config
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.monitoring.operational import load_config
from credit_risk_ml.retraining.holdout import verdict
from credit_risk_ml.retraining.retrain import augmented_splits
from scripts.feedback_split import TARGET, split_feedback

CONFIG = load_config()
SETTINGS = CONFIG["retraining"]
CRITERIA = SETTINGS["success_criteria"]


@pytest.fixture(scope="module")
def parts():
    spec = CONFIG["performance"]["batches"]["week_2"]
    frame = pd.read_csv(spec["features"]).merge(pd.read_csv(spec["labels"]), on="row_id")
    return frame, split_feedback(frame, SETTINGS["feedback_split"])


def test_trois_parts_disjointes_qui_couvrent_tout_le_lot(parts):
    frame, split = parts
    ids = {name: set(part["row_id"]) for name, part in split.items()}
    assert ids["train"].isdisjoint(ids["validation"]) and ids["train"].isdisjoint(ids["holdout"])
    assert ids["validation"].isdisjoint(ids["holdout"])
    assert set().union(*ids.values()) == set(frame["row_id"])
    assert {name: len(part) for name, part in split.items()} == {
        "train": 900, "validation": 600, "holdout": 1500}


def test_parts_stratifiees_sur_la_cible(parts):
    frame, split = parts
    for part in split.values():
        assert part[TARGET].mean() == pytest.approx(frame[TARGET].mean(), abs=0.01)


def test_le_jeu_de_test_d_origine_reste_inchange(parts):
    _, split = parts
    config = load_train_config("B")
    df = pd.read_csv(config["data"]["path"])
    base = prepare(df, config)
    augmented = augmented_splits(df, config, split["train"], split["validation"])
    assert augmented.x_test.equals(base.x_test) and augmented.y_test.equals(base.y_test)
    assert len(augmented.x_train) == len(base.x_train) + 900
    assert len(augmented.x_val) == len(base.x_val) + 600


def test_le_holdout_n_entre_jamais_dans_l_entrainement(parts):
    _, split = parts
    config = load_train_config("B")
    augmented = augmented_splits(pd.read_csv(config["data"]["path"]), config,
                                 split["train"], split["validation"])
    assert len(augmented.x_train) == len(augmented.y_train)
    holdout_ids = set(split["holdout"]["row_id"])
    train_ids = set(split["train"]["row_id"]) | set(split["validation"]["row_id"])
    assert holdout_ids.isdisjoint(train_ids)


@pytest.mark.parametrize(("gate", "gain", "expected"), [
    ("ACCEPT", 0.05, "SUCCESS"),
    ("ACCEPT", 0.007, "INSUFFICIENT"),
    ("REJECT", 0.05, "INSUFFICIENT"),
])
def test_verdict_exige_le_gate_et_un_gain_suffisant(gate, gain, expected):
    assert verdict(gate, gain, CRITERIA)["status"] == expected


def test_le_candidat_d_est_defini_a_partir_du_champion():
    assert SETTINGS["candidate"] == "D" and SETTINGS["based_on"] == "B"
    assert set(SETTINGS["files"]) == {"train", "validation", "holdout"}
