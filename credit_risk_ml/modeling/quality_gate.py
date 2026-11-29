"""Quality gate : évalue toutes les règles et décide ACCEPT ou REJECT."""

import argparse
import json
from pathlib import Path

import yaml

from credit_risk_ml.modeling.config import sha256_file

RULES_PATH = Path("configs/quality_gate.yaml")
BASELINE_PATH = Path("quality_gates/baseline_metrics.json")


def decide(metrics: dict, baseline: dict, rules: dict) -> dict:
    """metrics et baseline : métriques sur le test."""
    values = {
        "min_recall": metrics["recall"],
        "min_precision": metrics["precision"],
        "min_f1": metrics["f1"],
        "min_f1_gain_over_baseline": metrics["f1"] - baseline["f1"],
        "max_cost_per_client": metrics["cost_per_client"],
    }
    unknown = set(rules) - set(values)
    if unknown or not rules:
        raise ValueError(f"Règles inconnues ou absentes : {sorted(unknown)}")
    checks, reasons = [], []
    for rule, limit in rules.items():
        value = values[rule]
        passed = value <= limit if rule.startswith("max_") else value >= limit
        checks.append({"rule": rule, "limit": limit, "value": value, "passed": passed})
        if not passed:
            reasons.append(f"{rule} violée : {value:.4f} (limite {limit})")
    return {"decision": "REJECT" if reasons else "ACCEPT", "checks": checks, "reasons": reasons}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrics", default="reports/metrics.json")
    parser.add_argument("--model", default="models/model.joblib")
    parser.add_argument("--out", default="reports/quality_gate_decision.json")
    parser.add_argument("--report-only", action="store_true", help="code 0 même si REJECT")
    args = parser.parse_args(argv)

    metrics = json.loads(Path(args.metrics).read_text(encoding="utf-8"))["test"]
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    rules = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))["rules"]

    result = decide(metrics, baseline, rules)
    result = {"decision": result["decision"], "model_version": sha256_file(args.model), **result}
    Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print(f"{args.metrics} : {result['decision']}")
    for reason in result["reasons"]:
        print(f"  - {reason}")
    return 0 if args.report_only or result["decision"] == "ACCEPT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
