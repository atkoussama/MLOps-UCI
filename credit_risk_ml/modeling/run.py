"""Pipeline complet : prepare, train, evaluate, suivi MLflow, manifeste.

Usage : python -m credit_risk_ml.modeling.run [--candidate A] [--fit-proof]
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import pandas as pd

from credit_risk_ml.modeling import tracking
from credit_risk_ml.modeling.config import (
    load_config,
    sha256_code,
    sha256_config,
    sha256_file,
)
from credit_risk_ml.modeling.evaluate import evaluate
from credit_risk_ml.modeling.prepare import prepare
from credit_risk_ml.modeling.train import fit_rows, train


def write_json(path: Path, content) -> Path:
    path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", default="A")
    parser.add_argument("--fit-proof", action="store_true", help="vérifie l'absence de fuite")
    args = parser.parse_args()

    config = load_config(args.candidate)
    data_path = Path(config["data"]["path"])
    df = pd.read_csv(data_path)
    splits = prepare(df, config)

    if args.fit_proof:
        rows = fit_rows(train(splits.x_train, splits.y_train, config))
        print(f"lignes totales={len(df)} train={len(splits.x_train)} "
              f"validation={len(splits.x_val)} test={len(splits.x_test)}")
        print(f"lignes vues par le préprocesseur au fit={rows}")
        if rows != len(splits.x_train):
            raise SystemExit("FUITE : le préprocesseur a vu autre chose que le train")
        print("OK : ajustement sur le train uniquement")
        return

    state = tracking.git_state()
    if state["git_dirty"]:
        raise SystemExit("Code ou données non committés : faites un commit avant d'entraîner")
    tracking.check_server(config["mlflow"]["tracking_uri"])

    pipeline = train(splits.x_train, splits.y_train, config)
    metrics, proba = evaluate(pipeline, splits, config)

    out = Path("models")
    out.mkdir(exist_ok=True)
    model_path = out / "model.joblib"
    joblib.dump(pipeline, model_path)
    metrics_path = write_json(out / "metrics.json", metrics)
    write_json(out / "probabilities.json", proba.tolist())

    manifest = {
        "candidate": args.candidate,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        **state,
        "data_sha256": sha256_file(data_path),
        "config_sha256": sha256_config(config),
        "code_sha256": sha256_code(),
        "lock_sha256": sha256_file(Path("uv.lock")),
        "model_sha256": sha256_file(model_path),
        "seed": config["seed"],
        "fit_rows": fit_rows(pipeline),
        "decision_threshold": metrics["selected_threshold"],
        "features": config["features"],
        "model": config["model"],
        "metrics": metrics["test"],
        "model_path": model_path.as_posix(),
    }
    config_path = write_json(out / "config_effective.json", config)
    manifest.update(
        tracking.log_run(pipeline, config, manifest, metrics, [metrics_path, config_path])
    )
    write_json(out / "run_manifest.json", manifest)

    test = metrics["test"]
    print(f"candidat {args.candidate} | run_id={manifest['run_id']}")
    print(f"seuil={metrics['selected_threshold']} recall={test['recall']:.3f} "
          f"precision={test['precision']:.3f} f1={test['f1']:.3f} "
          f"coût/client={test['cost_per_client']:.3f}")


if __name__ == "__main__":
    main()
