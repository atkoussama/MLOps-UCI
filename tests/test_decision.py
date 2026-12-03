"""Performance différée et décision opérationnelle : règles, branches et scénarios week_1 / week_2."""

import pandas as pd
import pytest
import yaml

from credit_risk_ml.modeling.config import load_config as load_train_config
from credit_risk_ml.monitoring.action import decide
from credit_risk_ml.monitoring.operational import load_config
from credit_risk_ml.monitoring.performance import GATE, analyse, labels_for, load_candidate

CONFIG = load_config()
ACTION = CONFIG["action"]
PERF = CONFIG["performance"]
RULES = {k: v for k, v in yaml.safe_load(GATE.read_text("utf-8"))["rules"].items()
         if k != "min_f1_gain_over_baseline"}
COSTS = load_train_config()["business_costs"]


def ctx(drift="ALERT", labels=True, performance="DEGRADED", previous_better=False):
    return {"drift": drift, "labels": labels, "performance": performance,
            "previous_better": previous_better}


def action_for(**kwargs):
    return decide(ctx(**kwargs), ACTION["rules"], ACTION["default"])[0]


@pytest.mark.parametrize(("kwargs", "expected"), [
    ({"labels": False, "performance": None, "previous_better": None}, "COLLECT_LABELS"),
    ({"previous_better": True}, "ROLLBACK"),
    ({"previous_better": False}, "RETRAIN"),
    ({"performance": "STABLE"}, "INVESTIGATE"),
    ({"drift": "WATCH", "performance": "DEGRADED"}, "INVESTIGATE"),
    ({"drift": "NO_DRIFT", "performance": "DEGRADED"}, "INVESTIGATE"),
    ({"drift": "NO_DRIFT", "performance": "STABLE"}, "NO_ACTION"),
    ({"drift": "WATCH", "performance": "STABLE"}, "NO_ACTION"),
])
def test_table_de_decision(kwargs, expected):
    assert action_for(**kwargs) == expected


def test_la_trace_montre_la_premiere_regle_vraie():
    action, trace = decide(ctx(), ACTION["rules"], ACTION["default"])
    assert action == "RETRAIN"
    assert [step["matched"] for step in trace][:3] == [False, False, True]


def test_toutes_les_actions_ont_une_description():
    used = {rule["action"] for rule in ACTION["rules"]} | {ACTION["default"]}
    assert used <= set(ACTION["descriptions"])


@pytest.fixture(scope="module")
def results():
    champion, previous = load_candidate("B"), load_candidate("A")
    out = {}
    for name, spec in PERF["batches"].items():
        frame = pd.read_csv(spec["features"])
        y = labels_for(frame, spec["labels"], PERF["label_column"])
        out[name] = analyse(frame, y, champion, previous, RULES,
                            PERF["max_cost_increase_vs_test"], COSTS, min_gain=0.02)
    return out


def test_controle_negatif_week_1_est_stable(results):
    assert results["week_1"]["assessment"]["status"] == "STABLE"


def test_week_2_est_degradee_par_la_precision_et_le_cout(results):
    assessment = results["week_2"]["assessment"]
    assert assessment["status"] == "DEGRADED"
    assert set(assessment["violated_rules"]) == {"min_precision", "max_cost_increase_vs_test"}


def test_le_modele_sur_alerte_en_week_2(results):
    metrics = results["week_2"]["champion"]["metrics"]
    assert metrics["predicted_positive_rate"] > results["week_1"]["champion"]["metrics"]["predicted_positive_rate"]
    assert metrics["recall"] >= results["week_1"]["champion"]["metrics"]["recall"] - 0.05


def test_la_version_precedente_ne_fait_pas_mieux_donc_pas_de_rollback(results):
    assert results["week_2"]["previous"]["better_than_champion"] is False
    context = ctx(performance=results["week_2"]["assessment"]["status"],
                  previous_better=results["week_2"]["previous"]["better_than_champion"])
    assert decide(context, ACTION["rules"], ACTION["default"])[0] == "RETRAIN"


def test_label_manquant_est_une_erreur_explicite(tmp_path):
    frame = pd.DataFrame({"row_id": [1, 2]})
    labels = tmp_path / "labels.csv"
    pd.DataFrame({"row_id": [1], "default_next_month": [0]}).to_csv(labels, index=False)
    with pytest.raises(ValueError, match="sans label"):
        labels_for(frame, str(labels), "default_next_month")
