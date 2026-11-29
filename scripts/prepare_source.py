"""Télécharge le jeu UCI 350 et l'écrit avec les noms de colonnes du projet.

Usage : python scripts/prepare_source.py [--input fichier.csv]
"""

import argparse
from pathlib import Path

import pandas as pd

TARGET = "default_next_month"
FEATURES = (
    ["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE", "PAY_0"]
    + [f"PAY_{i}" for i in range(2, 7)]
    + [f"BILL_AMT{i}" for i in range(1, 7)]
    + [f"PAY_AMT{i}" for i in range(1, 7)]
)
OUTPUT = Path("data/source/credit_full.csv")


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Harmonise les noms selon la source (ucimlrepo : X1..X23 et Y ; Kaggle ; OpenML)."""
    mapping = {f"X{i}": name for i, name in enumerate(FEATURES, start=1)}
    mapping.update(
        {
            "PAY_1": "PAY_0",
            "Y": TARGET,
            "default.payment.next.month": TARGET,
            "default payment next month": TARGET,
        }
    )
    df = df.rename(columns=mapping)
    expected = FEATURES + [TARGET]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise SystemExit(f"Colonnes manquantes : {missing}\nColonnes reçues : {list(df.columns)}")
    return df[expected]


def download() -> pd.DataFrame:
    from ucimlrepo import fetch_ucirepo

    dataset = fetch_ucirepo(id=350)
    return pd.concat([dataset.data.features, dataset.data.targets], axis=1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", help="CSV déjà téléchargé (secours)")
    args = parser.parse_args()

    df = normalize(pd.read_csv(args.input) if args.input else download())
    if len(df) != 30_000:
        raise SystemExit(f"30000 lignes attendues, {len(df)} reçues")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT, index=False, lineterminator="\n")
    print(f"OK : {OUTPUT} ({len(df)} lignes, {df.shape[1]} colonnes)")


if __name__ == "__main__":
    main()
