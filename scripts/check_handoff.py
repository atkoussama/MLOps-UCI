"""Vérifie la checklist de passation. L'API doit tourner (make serve)."""

import json
import subprocess
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000"


def read(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def get(route: str) -> dict:
    with urllib.request.urlopen(API + route, timeout=5) as response:
        return json.load(response)


def candidates_ok() -> bool:
    expected = {"A": "ACCEPT", "B": "ACCEPT", "C": "REJECT"}
    return all(
        read(f"candidates/{c}/quality_gate_decision.json")["decision"] == decision
        and read(f"candidates/{c}/quality_gate_decision.json")["model_version"]
        == read(f"candidates/{c}/run_manifest.json")["model_sha256"]
        for c, decision in expected.items()
    )


def commits_exist() -> bool:
    return all(
        subprocess.run(
            ["git", "cat-file", "-e", read(f"candidates/{c}/run_manifest.json")["git_commit"]],
            capture_output=True,
            check=False,
        ).returncode
        == 0
        for c in "ABC"
    )


def git_clean() -> bool:
    output = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=True
    ).stdout
    return not output.strip()


CHECKS = {
    "Candidat principal ACCEPT": lambda: read("reports/quality_gate_decision.json")["decision"]
    == "ACCEPT",
    "Métriques identiques au manifeste A": lambda: read("reports/metrics.json")["test"]
    == read("candidates/A/run_manifest.json")["metrics"],
    "Baseline": lambda: read("quality_gates/baseline_metrics.json")["recall"] == 0,
    "Candidats A, B acceptés et C rejeté": candidates_ok,
    "Commits des manifestes présents dans ce dépôt": commits_exist,
    "Pipeline DVC": lambda: Path("dvc.yaml").exists() and Path("dvc.lock").exists(),
    "Scénarios ACCEPT et REJECT": lambda: [
        read(f"reports/scenarios/{s}/quality_gate_decision.json")["decision"]
        for s in ("accept", "reject")
    ]
    == ["ACCEPT", "REJECT"],
    "Contrat OpenAPI": lambda: Path("contracts/openapi.json").exists(),
    "Pool production réservé": lambda: all(
        Path(f"data/production/{n}.csv").exists() for n in ("pool", "week_1", "week_2")
    ),
    "API /health": lambda: get("/health")["status"] == "ok",
    "Champion servi par alias": lambda: get("/model-info")["alias"] == "champion",
    "Dépôt Git propre": git_clean,
}


def main() -> None:
    failed = 0
    for name, check in CHECKS.items():
        try:
            ok, detail = bool(check()), ""
        except Exception as exc:  # noqa: BLE001 - tout échec est signalé
            ok, detail = False, f" ({type(exc).__name__}: {exc})"
        failed += not ok
        print(f"{'OK ' if ok else 'KO '} {name}{detail}")
    print("À vérifier à la main : make docker-smoke, CI verte, captures.")
    if failed:
        raise SystemExit(f"{failed} contrôle(s) en échec")
    print("PASSATION PRÊTE")


if __name__ == "__main__":
    main()
