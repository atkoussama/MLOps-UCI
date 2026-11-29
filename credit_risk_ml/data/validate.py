"""Validation des données (Pandera). Code de sortie non nul si les données sont refusées.

Usage : python -m credit_risk_ml.data.validate [--data fichier.csv] [--out rapport.json]
"""

import argparse
import json
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
import yaml

TARGET = "default_next_month"
DEFAULT_DATA = "data/raw/credit.csv"
DEFAULT_OUT = "reports/data_validation.json"
ADHOC_OUT = "reports/data_validation_adhoc.json"
RULES_PATH = Path("configs/validation.yaml")


def build_schema() -> pa.DataFrameSchema:
    columns = {
        "row_id": pa.Column(int, pa.Check.ge(0), unique=True),
        "LIMIT_BAL": pa.Column(float, pa.Check.gt(0)),
        "SEX": pa.Column(int, pa.Check.isin([1, 2])),
        # 0, 5 et 6 ne sont pas documentés : acceptés, signalés dans le dictionnaire
        "EDUCATION": pa.Column(int, pa.Check.isin(list(range(7)))),
        "MARRIAGE": pa.Column(int, pa.Check.isin([0, 1, 2, 3])),
        "AGE": pa.Column(int, pa.Check.in_range(18, 100)),
        TARGET: pa.Column(int, pa.Check.isin([0, 1])),
    }
    for name in ["PAY_0"] + [f"PAY_{i}" for i in range(2, 7)]:
        columns[name] = pa.Column(int, pa.Check.in_range(-2, 8))
    for i in range(1, 7):
        columns[f"BILL_AMT{i}"] = pa.Column(float)  # un relevé peut être négatif
        columns[f"PAY_AMT{i}"] = pa.Column(float, pa.Check.ge(0))
    return pa.DataFrameSchema(columns, strict=True, coerce=True)


def validate(df: pd.DataFrame, rules: dict) -> dict:
    """Renvoie le rapport : status, rows, checks, errors."""
    errors = []
    try:
        build_schema().validate(df, lazy=True)
    except pa.errors.SchemaErrors as exc:
        for case in exc.failure_cases.head(50).to_dict("records"):
            errors.append(
                {
                    "column": str(case["column"]),
                    "check": str(case["check"]),
                    "value": str(case["failure_case"]),
                }
            )
    schema_ok = not errors

    volume_ok = len(df) >= rules["min_rows"]
    if not volume_ok:
        errors.append({"column": "-", "check": "min_rows", "value": str(len(df))})

    rate = None
    if TARGET in df.columns:
        rate = float(pd.to_numeric(df[TARGET], errors="coerce").mean())
    bounds = rules["positive_rate"]
    rate_ok = rate is not None and bounds["min"] <= rate <= bounds["max"]
    if not rate_ok:
        errors.append({"column": TARGET, "check": "positive_rate", "value": str(rate)})

    return {
        "status": "FAILED" if errors else "PASSED",
        "rows": len(df),
        "checks": {"schema": schema_ok, "min_rows": volume_ok, "positive_rate": rate_ok},
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=DEFAULT_DATA)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    # un contrôle ponctuel n'écrase pas le rapport du pipeline
    out = Path(args.out or (DEFAULT_OUT if args.data == DEFAULT_DATA else ADHOC_OUT))

    rules = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))
    report = validate(pd.read_csv(args.data), rules)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"{args.data} : {report['status']} ({report['rows']} lignes)")
    for error in report["errors"][:10]:
        print(f"  - {error['column']} : règle {error['check']} violée ({error['value']})")
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
