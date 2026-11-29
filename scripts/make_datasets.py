"""Découpe les données : train/test, pool de production, semaines 1 et 2, labels différés.

À exécuter une seule fois. Ajouter --force pour régénérer.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

SEED = 42
TARGET = "default_next_month"
LABEL_DATE = "2026-12-15"  # date simulée d'arrivée des labels

SOURCE = Path("data/source/credit_full.csv")
RAW = Path("data/raw/credit.csv")
POOL = Path("data/production/pool.csv")
WEEK_1 = Path("data/production/week_1.csv")
WEEK_2 = Path("data/production/week_2.csv")
LABELS_2 = Path("data/feedback/labels_week_2.csv")


def degrade(week: pd.DataFrame) -> pd.DataFrame:
    """Scénario simulé "ralentissement économique" : plus de retards, limites en baisse."""
    week = week.copy()
    rng = np.random.default_rng(SEED)
    delay = rng.choice([0, 1, 2], size=len(week), p=[0.4, 0.4, 0.2])
    week["PAY_0"] = (week["PAY_0"] + delay).clip(upper=8)
    week["LIMIT_BAL"] = (week["LIMIT_BAL"] * 0.7).round().astype(int)
    return week


def write(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")
    print(f"{path} : {len(df)} lignes")


def main() -> None:
    if RAW.exists() and "--force" not in sys.argv:
        raise SystemExit(f"{RAW} existe déjà : les données sont figées (--force pour régénérer)")
    df = pd.read_csv(SOURCE)
    df.insert(0, "row_id", range(len(df)))

    raw, pool = train_test_split(df, test_size=0.20, stratify=df[TARGET], random_state=SEED)
    week_1, week_2 = train_test_split(pool, test_size=0.5, stratify=pool[TARGET], random_state=SEED)
    week_2 = degrade(week_2)

    write(raw, RAW)
    write(pool, POOL)
    write(week_1.drop(columns=TARGET), WEEK_1)
    write(week_2.drop(columns=TARGET), WEEK_2)
    write(week_2[["row_id", TARGET]].assign(label_date=LABEL_DATE), LABELS_2)


if __name__ == "__main__":
    main()
