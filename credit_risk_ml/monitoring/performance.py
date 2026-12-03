"""Performance différée : que valent vraiment les prédictions, maintenant que les labels sont là ?

Usage : python -m credit_risk_ml.monitoring.performance   (ou : make performance-week2)

Ordre imposé : le rapport de dérive (make monitor) doit exister et être archivé AVANT de
révéler les labels. On mesure le champion (et la version précédente) sur week_1 (contrôle
négatif) et week_2 (incident), avec les mêmes seuils que le quality gate.
"""

import json
import subprocess
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
import yaml

from credit_risk_ml.modeling.config import load_config as load_train_config
from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.modeling.evaluate import metrics_at
from credit_risk_ml.monitoring import journal
from credit_risk_ml.monitoring.operational import RELEASE_MANIFEST, load_config

DRIFT_REPORT = Path("reports/monitoring/drift_report.json")
GATE = Path("configs/quality_gate.yaml")
PROMOTION_POLICY = Path("configs/promotion_policy.yaml")


def load_candidate(candidate: str) -> dict:
    folder = Path("candidates") / candidate
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    test = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))["test"]
    return {"candidate": candidate, "pipeline": joblib.load(folder / "model.joblib"),
            "threshold": manifest["decision_threshold"], "test": test}


def labels_for(frame: pd.DataFrame, path: str, column: str) -> pd.Series:
    labels = pd.read_csv(path)[["row_id", column]]
    merged = frame[["row_id"]].merge(labels, on="row_id", how="left")
    if merged[column].isna().any():
        raise ValueError(f"{int(merged[column].isna().sum())} lignes sans label dans {path}")
    return merged[column].reset_index(drop=True)


def score(model: dict, frame: pd.DataFrame, y: pd.Series, costs: dict) -> dict:
    proba = model["pipeline"].predict_proba(frame[list(model["pipeline"].feature_names_in_)])[:, 1]
    result = metrics_at(y, proba, model["threshold"], costs)
    result["predicted_positive_rate"] = float((proba >= model["threshold"]).mean())
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in result.items()}


def assess(metrics: dict, test_cost: float, rules: dict, max_increase: float) -> dict:
    increase = metrics["cost_per_client"] / test_cost - 1
    checks = [
        {"rule": name, "limit": rules[name], "value": metrics[key], "passed": ok(metrics[key], rules[name], kind)}
        for name, key, kind in (("min_recall", "recall", "min"), ("min_precision", "precision", "min"),
                                ("min_f1", "f1", "min"), ("max_cost_per_client", "cost_per_client", "max"))
        if name in rules
    ]
    checks.append({"rule": "max_cost_increase_vs_test", "limit": max_increase,
                   "value": round(increase, 4), "passed": increase <= max_increase})
    failed = [c["rule"] for c in checks if not c["passed"]]
    return {"status": "DEGRADED" if failed else "STABLE", "violated_rules": failed, "checks": checks,
            "cost_increase_vs_test": round(increase, 4)}


def ok(value: float, limit: float, kind: str) -> bool:
    return value >= limit if kind == "min" else value <= limit


def analyse(frame: pd.DataFrame, y: pd.Series, champion: dict, previous: dict | None,
            rules: dict, max_increase: float, costs: dict, min_gain: float) -> dict:
    metrics = score(champion, frame, y, costs)
    result = {
        "rows": len(frame), "positive_rate_actual": round(float(y.mean()), 4),
        "champion": {"candidate": champion["candidate"], "threshold": champion["threshold"],
                     "metrics": metrics, "test_reference": {
                         k: round(champion["test"][k], 4)
                         for k in ("recall", "precision", "f1", "cost_per_client")}},
        "assessment": assess(metrics, champion["test"]["cost_per_client"], rules, max_increase),
        "previous": None,
    }
    if previous is not None:
        prev_metrics = score(previous, frame, y, costs)
        result["previous"] = {
            "candidate": previous["candidate"], "metrics": prev_metrics,
            "better_than_champion": bool(
                prev_metrics["cost_per_client"] <= metrics["cost_per_client"] - min_gain),
        }
    return result


def git_state() -> dict:
    def run(*args):
        return subprocess.run(["git", *args], check=False, capture_output=True, text=True)
    head = run("rev-parse", "HEAD")
    tracked = run("ls-files", "--error-unmatch", str(DRIFT_REPORT)).returncode == 0
    clean = run("diff", "--quiet", "--", str(DRIFT_REPORT)).returncode == 0
    return {"git_commit": head.stdout.strip() if head.returncode == 0 else "unknown",
            "drift_report_committed_unchanged": bool(tracked and clean)}


def main() -> None:
    config = load_config()
    perf = config["performance"]
    if not DRIFT_REPORT.exists():
        raise SystemExit("Rapport de dérive absent : lancez make monitor, puis archivez-le "
                         "(git commit) AVANT de révéler les labels.")
    drift = json.loads(DRIFT_REPORT.read_text(encoding="utf-8"))
    manifest = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))
    rules = yaml.safe_load(GATE.read_text(encoding="utf-8"))["rules"]
    rules = {k: v for k, v in rules.items() if k != "min_f1_gain_over_baseline"}
    min_gain = yaml.safe_load(PROMOTION_POLICY.read_text(encoding="utf-8"))["promotion"]["minimum_cost_gain"]
    costs = load_train_config()["business_costs"]
    champion = load_candidate(manifest["candidate"])
    previous = load_candidate(manifest["previous_candidate"]) if manifest.get("previous_candidate") else None
    column = perf["label_column"]
    git = git_state()

    folder = journal.monitoring_dir()
    for name, spec in perf["batches"].items():
        frame = pd.read_csv(spec["features"])
        y = labels_for(frame, spec["labels"], column)
        available = None
        if name == "week_2":
            available = str(pd.read_csv(spec["labels"])["label_date"].iloc[0])
        report = {
            "timestamp": journal.now_iso(), "batch": name,
            "role": "incident" if name == "week_2" else "contrôle négatif",
            "scored_on": spec["scored_on"], "labels_available_on": available,
            "label_delay_days": (date.fromisoformat(available) - date.fromisoformat(spec["scored_on"])).days
            if available else None,
            "simulated_dates": perf["simulated_dates"],
            "labels_source": spec["labels"], "labels_sha256": sha256_file(Path(spec["labels"])),
            "model_version": manifest["version"], "drift_status_before_labels": drift[
                "incident" if name == "week_2" else "negative_control"]["status"],
            "drift_report_sha256": sha256_file(DRIFT_REPORT), **git,
            **analyse(frame, y, champion, previous, rules, perf["max_cost_increase_vs_test"], costs, min_gain),
        }
        (folder / f"performance_{name}.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        m, a = report["champion"]["metrics"], report["assessment"]
        prev = report["previous"]
        print(f"[{name}] {a['status']} | recall {m['recall']:.3f} | précision {m['precision']:.3f} | "
              f"F1 {m['f1']:.3f} | coût {m['cost_per_client']:.3f} ({a['cost_increase_vs_test']:+.1%} vs test)"
              + (f" | règles violées : {a['violated_rules']}" if a["violated_rules"] else ""))
        if prev:
            print(f"        version précédente ({prev['candidate']}) : coût {prev['metrics']['cost_per_client']:.3f} "
                  f"-> meilleure que le champion : {prev['better_than_champion']}")
    if not git["drift_report_committed_unchanged"]:
        print("ATTENTION : le rapport de dérive n'est pas archivé dans Git avant la révélation des labels.")


if __name__ == "__main__":
    main()
