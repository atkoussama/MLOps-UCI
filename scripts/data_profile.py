"""Écrit reports/data_profile.json : effectifs, taux de positifs et empreintes SHA-256."""

import hashlib
import json
from pathlib import Path

import pandas as pd

TARGET = "default_next_month"
FILES = [
    "data/source/credit_full.csv",
    "data/raw/credit.csv",
    "data/production/pool.csv",
    "data/production/week_1.csv",
    "data/production/week_2.csv",
    "data/feedback/labels_week_2.csv",
]
OUTPUT = Path("reports/data_profile.json")


def profile(path: Path) -> dict:
    df = pd.read_csv(path)
    info = {
        "rows": len(df),
        "columns": df.shape[1],
        "missing_values": int(df.isna().sum().sum()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    if TARGET in df.columns:
        info["positive_rate"] = round(float(df[TARGET].mean()), 4)
    return info


def main() -> None:
    result = {name: profile(Path(name)) for name in FILES}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
