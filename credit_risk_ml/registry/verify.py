"""Vérifie que le service sert bien le champion annoncé par le manifeste de release.

Usage : python -m credit_risk_ml.registry.verify [--url http://127.0.0.1:8000]
        (ou : make verify-release [URL=http://127.0.0.1:8000])

Compare GET /model-info avec reports/release_manifest.json. Code de sortie 1 si écart.
Écrit reports/release_verification.json.
"""

import argparse
import json
import urllib.request
from pathlib import Path

from credit_risk_ml.registry.release_log import write_report

MANIFEST = Path("reports/release_manifest.json")


def compare(info: dict, manifest: dict) -> list[dict]:
    """Un contrôle par champ d'identité : {field, expected, served, passed}."""
    pairs = [
        ("version", manifest["version"], info.get("version")),
        ("run_id", manifest["training_run_id"], info.get("run_id")),
        ("data_sha256", manifest["data_sha256"], info.get("data_sha256")),
        ("gate_decision", manifest["quality_gate"], info.get("gate_decision")),
        ("decision_threshold", float(manifest["decision_threshold"]), info.get("decision_threshold")),
    ]
    return [
        {"field": name, "expected": expected, "served": served, "passed": expected == served}
        for name, expected, served in pairs
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    if not MANIFEST.exists():
        raise SystemExit("reports/release_manifest.json absent : lancez make release-manifest")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    try:
        with urllib.request.urlopen(f"{args.url}/model-info", timeout=10) as response:
            info = json.loads(response.read())
    except OSError as exc:
        raise SystemExit(f"Service injoignable sur {args.url} : lancez make serve") from exc

    checks = compare(info, manifest)
    status = "OK" if all(c["passed"] for c in checks) else "MISMATCH"
    write_report(
        "release_verification",
        {"url": args.url, "status": status, "model_version": manifest["version"], "checks": checks},
    )
    for check in checks:
        mark = "ok " if check["passed"] else "ÉCART"
        print(f"  [{mark}] {check['field']}: attendu {check['expected']} | servi {check['served']}")
    print(f"Vérification : {status} (service {args.url}, version {manifest['version']})")
    raise SystemExit(0 if status == "OK" else 1)


if __name__ == "__main__":
    main()
