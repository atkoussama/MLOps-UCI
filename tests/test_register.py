"""Tests de l'enregistrement des candidats (sans serveur MLflow)."""

import json
import sys

import pytest

from credit_risk_ml.registry import register, release_log


@pytest.fixture
def reports(tmp_path, monkeypatch):
    monkeypatch.setattr(release_log, "REPORTS", tmp_path)
    monkeypatch.setattr(release_log, "HISTORY", tmp_path / "release_history.jsonl")
    return tmp_path


def test_candidat_rejete_refuse_avant_mlflow(reports, monkeypatch):
    """Le candidat C (gate REJECT) est refusé sans même contacter MLflow."""
    monkeypatch.setattr(sys, "argv", ["register", "C", "--alias", "challenger"])
    with pytest.raises(SystemExit) as exc:
        register.main()
    assert exc.value.code == 2
    report = json.loads((reports / "registration.json").read_text(encoding="utf-8"))
    assert report["status"] == "REFUSED"
    assert report["candidate"] == "C"
    assert any("REJECT" in reason for reason in report["reasons"])


def test_historique_ajoute_une_ligne_par_decision(reports):
    release_log.write_report("registration", {"candidate": "A", "status": "REGISTERED"})
    release_log.write_report("registration", {"candidate": "B", "status": "REGISTERED"})
    lines = (reports / "release_history.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["candidate"] for line in lines] == ["A", "B"]
    assert all(json.loads(line)["event"] == "registration" for line in lines)
