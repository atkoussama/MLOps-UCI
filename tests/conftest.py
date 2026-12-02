"""Les tests n'écrivent jamais dans reports/monitoring : journaux redirigés vers un dossier temporaire."""

import pytest


@pytest.fixture(autouse=True)
def isolated_monitoring_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("MONITORING_DIR", str(tmp_path / "monitoring"))
