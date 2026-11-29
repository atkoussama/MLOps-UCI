"""Run MLflow et manifeste de traçabilité."""

import subprocess
import urllib.request
from pathlib import Path

# Les sorties (candidates/, reports/, docs/) ne rendent pas le code "sale".
SOURCES = [
    "credit_risk_ml", "configs", "scripts", "data", "pyproject.toml", "uv.lock", "Makefile",
]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def git_state() -> dict:
    return {
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain", "--", *SOURCES)),
    }


def check_server(uri: str) -> None:
    try:
        urllib.request.urlopen(f"{uri}/health", timeout=5)
    except OSError as exc:
        raise SystemExit(
            f"MLflow injoignable sur {uri} : lancez 'make mlflow-server' dans un autre terminal"
        ) from exc


def log_run(pipeline, config: dict, manifest: dict, metrics: dict, files: list[Path]) -> dict:
    """Crée le run MLflow et renvoie run_id et URI du modèle."""
    import mlflow
    import mlflow.sklearn

    mlflow.set_tracking_uri(config["mlflow"]["tracking_uri"])
    mlflow.set_experiment(config["mlflow"]["experiment_name"])
    with mlflow.start_run(run_name=f"candidat-{config['candidate']}") as run:
        mlflow.log_params({f"model_{k}": v for k, v in config["model"].items()})
        mlflow.log_params(
            {"seed": config["seed"], "selected_threshold": metrics["selected_threshold"]}
        )
        mlflow.log_metrics(
            {
                f"{part}_{name}": value
                for part in ("validation", "test")
                for name, value in metrics[part].items()
            }
        )
        mlflow.log_metrics({"test_roc_auc": metrics["test_roc_auc"]})
        mlflow.set_tags(
            {k: str(v) for k, v in manifest.items() if k.endswith("sha256") or k.startswith("git_")}
        )
        info = mlflow.sklearn.log_model(
            pipeline, name="model", serialization_format="cloudpickle"
        )
        for path in files:
            mlflow.log_artifact(str(path), artifact_path="evidence")
        return {"run_id": run.info.run_id, "model_uri": info.model_uri}
