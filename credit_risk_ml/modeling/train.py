"""Construction et ajustement du Pipeline (préprocesseur + modèle)."""

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MODELS = {
    "logistic_regression": LogisticRegression,
    "random_forest": RandomForestClassifier,
}


def build_pipeline(config: dict) -> Pipeline:
    params = dict(config["model"])
    model = MODELS[params.pop("type")](random_state=config["seed"], **params)
    preprocessor = ColumnTransformer(
        [
            ("num", StandardScaler(), config["features"]["numeric"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), config["features"]["categorical"]),
        ]
    )
    return Pipeline([("preprocessor", preprocessor), ("model", model)])


def train(x_train, y_train, config: dict) -> Pipeline:
    """Ajuste tout le Pipeline sur le train uniquement."""
    return build_pipeline(config).fit(x_train, y_train)


def fit_rows(pipeline: Pipeline) -> int:
    """Nombre de lignes réellement vues par le préprocesseur au fit."""
    scaler = pipeline.named_steps["preprocessor"].named_transformers_["num"]
    return int(scaler.n_samples_seen_)
