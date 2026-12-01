"""Le journal de release garde l'historique et sépare les preuves de chaque scénario."""

import json

import pytest

from credit_risk_ml.registry import release_log


@pytest.fixture
def reports(tmp_path, monkeypatch):
    monkeypatch.setattr(release_log, "REPORTS", tmp_path)
    monkeypatch.setattr(release_log, "HISTORY", tmp_path / "release_history.jsonl")
    return tmp_path


def test_scenario_copie_la_preuve_sans_ecraser_les_autres(reports, monkeypatch):
    monkeypatch.setenv("RELEASE_SCENARIO", "3a-refus")
    release_log.write_report("rollback_decision", {"decision": "REFUSED"})
    monkeypatch.setenv("RELEASE_SCENARIO", "3b-ok")
    release_log.write_report("rollback_decision", {"decision": "ROLLBACK"})
    refused = reports / "scenarios" / "release" / "3a-refus" / "rollback_decision.json"
    done = reports / "scenarios" / "release" / "3b-ok" / "rollback_decision.json"
    assert json.loads(refused.read_text(encoding="utf-8"))["decision"] == "REFUSED"
    assert json.loads(done.read_text(encoding="utf-8"))["decision"] == "ROLLBACK"
    assert json.loads((reports / "rollback_decision.json").read_text("utf-8"))["decision"] == "ROLLBACK"


def test_sans_scenario_aucun_dossier_supplementaire(reports, monkeypatch):
    monkeypatch.setenv("RELEASE_SCENARIO", "")
    release_log.write_report("promotion_decision", {"decision": "PROMOTE"})
    assert not (reports / "scenarios").exists()
    assert len((reports / "release_history.jsonl").read_text("utf-8").splitlines()) == 1
