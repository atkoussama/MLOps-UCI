"""Runbook, chronologie, postmortem : à jour avec les rapports et cohérents entre eux."""

import pytest

from scripts.gen_incident_docs import BUILDERS, FILES, facts, load_context


@pytest.fixture(scope="module")
def ctx():
    return load_context()


@pytest.mark.parametrize("name", list(BUILDERS))
def test_document_a_jour_avec_les_rapports(name, ctx):
    """Échec = relancer make incident-docs après avoir changé un rapport."""
    assert FILES[name].read_text(encoding="utf-8") == BUILDERS[name](ctx)


def test_responsable_et_reevaluation_identiques_dans_tous_les_documents(ctx):
    f = facts(ctx)
    for name in ("timeline", "postmortem", "runbook"):
        text = FILES[name].read_text(encoding="utf-8")
        assert f["owner"] in text, name
    for name in ("timeline", "postmortem"):
        assert f["reeval"] in FILES[name].read_text(encoding="utf-8")
    assert f["reeval"] == ctx["action"]["reevaluate_when"]


def test_memes_dates_et_metriques_dans_chronologie_et_postmortem(ctx):
    f = facts(ctx)
    for name in ("timeline", "postmortem"):
        text = FILES[name].read_text(encoding="utf-8")
        for value in (f["scored"], f["labels"], f["cost"], f["precision"], f["action"]):
            assert value in text, (name, value)


def test_la_decision_documentee_est_celle_de_action_json(ctx):
    assert facts(ctx)["action"] == ctx["action"]["action"]
    assert ctx["action"]["action"] in FILES["synthese"].read_text(encoding="utf-8")
