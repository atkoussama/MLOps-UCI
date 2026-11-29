"""Produit des jeux volontairement invalides, pour tester la validation (P1.4)."""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw/credit.csv")
OUT = Path("data/external")


def main() -> None:
    sample = pd.read_csv(RAW).head(100)
    OUT.mkdir(parents=True, exist_ok=True)

    schema = sample.rename(columns={"LIMIT_BAL": "CREDIT_LIMIT"})
    schema.to_csv(OUT / "invalid_schema.csv", index=False, lineterminator="\n")

    values = sample.astype(object)
    values.loc[0, "SEX"] = 7
    values.loc[1, "AGE"] = -5
    values.loc[2, "EDUCATION"] = 9
    values.loc[3, "LIMIT_BAL"] = "inconnu"
    values.loc[4, "PAY_0"] = None
    values.loc[5, "BILL_AMT1"] = None
    values.to_csv(OUT / "invalid_values.csv", index=False, lineterminator="\n")
    print(f"OK : {OUT}/invalid_schema.csv et {OUT}/invalid_values.csv")


if __name__ == "__main__":
    main()
