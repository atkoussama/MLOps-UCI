"""Compare deux exécutions identiques (reports/snapshots/A et B)."""

import json
from pathlib import Path

BASE = Path("reports/snapshots")
SAME = ["git_commit", "data_sha256", "config_sha256", "code_sha256", "lock_sha256",
        "seed", "fit_rows", "decision_threshold", "model"]
TOLERANCE = 1e-12


def load(label: str, name: str):
    return json.loads((BASE / label / name).read_text(encoding="utf-8"))


def main() -> None:
    a, b = load("A", "run_manifest.json"), load("B", "run_manifest.json")
    pa, pb = load("A", "probabilities.json"), load("B", "probabilities.json")
    max_diff = max(abs(x - y) for x, y in zip(pa, pb, strict=True))
    checks = {key: a[key] == b[key] for key in SAME}
    checks["metrics"] = load("A", "metrics.json") == load("B", "metrics.json")
    checks["probabilities"] = max_diff <= TOLERANCE
    checks["distinct_run_id"] = a["run_id"] != b["run_id"]
    result = {
        "identical": all(checks.values()),
        "checks": checks,
        "max_probability_difference": max_diff,
        "run_id_A": a["run_id"],
        "run_id_B": b["run_id"],
    }
    Path("reports/compare_AB.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if not result["identical"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
