"""Ré-entraîne le candidat D avec les labels différés de la semaine 2.

Usage : python -m credit_risk_ml.retraining.retrain   (ou : make retrain)

Même chaîne que modeling/run.py (entraînement, évaluation, MLflow, manifeste), avec une seule
différence : une part des lignes étiquetées de la semaine 2 est ajoutée à l'entraînement et à la
validation. Le jeu de TEST d'origine reste strictement inchangé, et le contrôle (holdout) de la
semaine 2 n'est jamais utilisé. Les sorties vont dans candidates/D (le dossier models/ n'est pas touché).
"""

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import joblib
import pandas as pd

from credit_risk_ml.modeling import tracking
from credit_risk_ml.modeling.config import load_config, sha256_code, sha256_config, sha256_file
from credit_risk_ml.modeling.evaluate import evaluate
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.modeling.train import fit_rows, train
from credit_risk_ml.monitoring.operational import load_config as load_monitoring_config


def augmented_splits(df: pd.DataFrame, config: dict, extra_train: pd.DataFrame, extra_val: pd.DataFrame):
    """Splits d'origine + lignes de feedback en train et en validation ; test inchangé."""
    base = prepare(df, config)
    features = config["features"]["numeric"] + config["features"]["categorical"]
    target = config["data"]["target"]
    return replace(
        base,
        x_train=pd.concat([base.x_train, extra_train[features]]),
        y_train=pd.concat([base.y_train, extra_train[target]]),
        x_val=pd.concat([base.x_val, extra_val[features]]),
        y_val=pd.concat([base.y_val, extra_val[target]]),
    )


def write_json(path: Path, content) -> Path:
    path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    settings = load_monitoring_config()["retraining"]
    candidate = settings["candidate"]
    config = load_config(settings["based_on"])
    config["candidate"] = candidate
    data_path = Path(config["data"]["path"])
    files = {name: Path(path) for name, path in settings["files"].items() if name != "holdout"}
    state = tracking.git_state()
    if state["git_dirty"]:
        raise SystemExit("Code ou données non committés : faites un commit avant d'entraîner")
    tracking.check_server(config["mlflow"]["tracking_uri"])

    df = pd.read_csv(data_path)
    splits = augmented_splits(df, config, pd.read_csv(files["train"]), pd.read_csv(files["validation"]))
    pipeline = train(splits.x_train, splits.y_train, config)
    metrics, _ = evaluate(pipeline, splits, config)

    out = Path("candidates") / candidate
    out.mkdir(parents=True, exist_ok=True)
    model_path = out / "model.joblib"
    joblib.dump(pipeline, model_path)
    metrics_path = write_json(out / "metrics.json", metrics)
    config_path = write_json(out / "config_effective.json", config)
    manifest = {
        "candidate": candidate, "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        **state, "data_sha256": sha256_file(data_path),
        "feedback_sha256": {name: sha256_file(path) for name, path in files.items()},
        "retrained_from": settings["based_on"],
        "config_sha256": sha256_config(config), "code_sha256": sha256_code(),
        "lock_sha256": sha256_file(Path("uv.lock")), "model_sha256": sha256_file(model_path),
        "seed": config["seed"], "fit_rows": fit_rows(pipeline),
        "decision_threshold": metrics["selected_threshold"], "features": config["features"],
        "model": config["model"], "metrics": metrics["test"], "model_path": model_path.as_posix(),
    }
    manifest.update(tracking.log_run(pipeline, config, manifest, metrics, [metrics_path, config_path]))
    write_json(out / "run_manifest.json", manifest)
    test = metrics["test"]
    print(f"candidat {candidate} (ré-entraîné depuis {settings['based_on']}) | run_id={manifest['run_id']}")
    print(f"lignes d'entraînement={manifest['fit_rows']} | seuil={metrics['selected_threshold']} | "
          f"TEST recall={test['recall']:.3f} précision={test['precision']:.3f} "
          f"F1={test['f1']:.3f} coût/client={test['cost_per_client']:.3f}")


if __name__ == "__main__":
    main()
