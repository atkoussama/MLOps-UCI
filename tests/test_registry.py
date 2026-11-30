import json

import pytest

from credit_risk_ml.registry.common import REQUIRED_TAGS, check_tags
from credit_risk_ml.registry.register_initial import CANDIDATE, candidate_tags


def test_accepted_candidate_has_consistent_evidence():
    model_uri, tags = candidate_tags(CANDIDATE)
    assert model_uri and set(REQUIRED_TAGS) <= set(tags)


@pytest.mark.parametrize("change", [{"gate_decision": "REJECT"}, {"run_id": ""}])
def test_rejected_or_incomplete_model_is_refused(change):
    _, tags = candidate_tags(CANDIDATE)
    with pytest.raises(ValueError):
        check_tags(tags | change)


def test_decision_of_another_model_is_refused(tmp_path):
    for name in ["run_manifest.json", "quality_gate_decision.json", "model.joblib"]:
        (tmp_path / name).write_bytes((CANDIDATE / name).read_bytes())
    gate = json.loads((tmp_path / "quality_gate_decision.json").read_text())
    gate["model_version"] = "autre"
    (tmp_path / "quality_gate_decision.json").write_text(json.dumps(gate))
    with pytest.raises(ValueError):
        candidate_tags(tmp_path)
