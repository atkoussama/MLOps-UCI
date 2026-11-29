"""Découpage train / validation / test, stratifié et reproductible."""

from dataclasses import dataclass

import pandas as pd
from sklearn.model_selection import train_test_split


@dataclass
class Splits:
    x_train: pd.DataFrame
    y_train: pd.Series
    x_val: pd.DataFrame
    y_val: pd.Series
    x_test: pd.DataFrame
    y_test: pd.Series


def prepare(df: pd.DataFrame, config: dict) -> Splits:
    features = config["features"]["numeric"] + config["features"]["categorical"]
    forbidden = set(features) & (set(config["excluded"]) | {config["data"]["target"]})
    if forbidden:
        raise ValueError(f"Colonnes interdites dans les features : {sorted(forbidden)}")
    x, y = df[features], df[config["data"]["target"]]
    seed = config["seed"]
    x_dev, x_test, y_dev, y_test = train_test_split(
        x, y, test_size=config["test_size"], stratify=y, random_state=seed
    )
    x_train, x_val, y_train, y_val = train_test_split(
        x_dev, y_dev, test_size=config["validation_size"], stratify=y_dev, random_state=seed
    )
    return Splits(x_train, y_train, x_val, y_val, x_test, y_test)
