"""Détection de dérive des données d'entrée, sans utiliser les labels.

Usage : python -m credit_risk_ml.monitoring.drift   (ou : make monitor)

Pour chaque variable on compare le lot de production à la référence :
  - variables numériques : PSI (déciles de la référence ; une classe par valeur si peu de valeurs
    distinctes, comme les codes PAY_x) ; la statistique de Kolmogorov-Smirnov est ajoutée pour info ;
  - variables catégorielles : plus grand écart de fréquence sur une modalité.
Règle globale contre l'alert fatigue : une seule variable en dérive = WATCH, plusieurs = ALERT.
Une dérive des entrées ne prouve PAS une baisse de performance : seuls les labels le diront.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from credit_risk_ml.modeling.config import sha256_file
from credit_risk_ml.monitoring import journal
from credit_risk_ml.monitoring.operational import CONFIG, load_config

EPS = 1e-4


def proportions(reference: pd.Series, batch: pd.Series, bins: int, max_discrete: int):
    """Proportions de la référence et du lot sur les mêmes classes."""
    if reference.nunique() <= max_discrete:
        classes = sorted(reference.unique())
        known = batch.isin(classes)
        counts_ref = reference.value_counts().reindex(classes, fill_value=0).to_numpy()
        counts_batch = batch[known].value_counts().reindex(classes, fill_value=0).to_numpy()
        counts_ref = np.append(counts_ref, 0)
        counts_batch = np.append(counts_batch, int((~known).sum()))  # valeurs jamais vues
    else:
        edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1))[1:-1])
        counts_ref = np.bincount(np.digitize(reference, edges), minlength=len(edges) + 1)
        counts_batch = np.bincount(np.digitize(batch, edges), minlength=len(edges) + 1)
    return counts_ref / counts_ref.sum(), counts_batch / counts_batch.sum()


def psi(reference: pd.Series, batch: pd.Series, bins: int = 10, max_discrete: int = 12) -> float:
    p_ref, p_batch = proportions(reference, batch, bins, max_discrete)
    p_ref, p_batch = np.clip(p_ref, EPS, None), np.clip(p_batch, EPS, None)
    return float(np.sum((p_batch - p_ref) * np.log(p_batch / p_ref)))


def frequency_gap(reference: pd.Series, batch: pd.Series) -> float:
    classes = sorted(set(reference.unique()) | set(batch.unique()))
    p_ref = reference.value_counts(normalize=True).reindex(classes, fill_value=0)
    p_batch = batch.value_counts(normalize=True).reindex(classes, fill_value=0)
    return float((p_ref - p_batch).abs().max())


def feature_report(name: str, kind: str, reference: pd.Series, batch: pd.Series, measures: dict):
    spec = measures[kind]
    if kind == "numeric":
        value = psi(reference, batch, spec["bins"], spec["max_discrete_values"])
        extra = {"ks_statistic": round(float(ks_2samp(reference, batch).statistic), 4),
                 "reference_mean": round(float(reference.mean()), 3),
                 "batch_mean": round(float(batch.mean()), 3)}
    else:
        value = frequency_gap(reference, batch)
        extra = {}
    return {"feature": name, "type": kind, "measure": spec["name"], "value": round(value, 4),
            "threshold": spec["threshold"], "drifted": bool(value >= spec["threshold"]), **extra}


def status_of(drifted: int, minimum: int) -> str:
    return "NO_DRIFT" if drifted == 0 else ("WATCH" if drifted < minimum else "ALERT")


def evaluate(reference: pd.DataFrame, batch: pd.DataFrame, drift_config: dict) -> dict:
    features = [
        feature_report(name, kind, reference[name], batch[name], drift_config["measures"])
        for kind, names in drift_config["features"].items() for name in names
    ]
    drifted = [f["feature"] for f in features if f["drifted"]]
    minimum = drift_config["alert_rule"]["min_drifted_features"]
    status = status_of(len(drifted), minimum)
    groups = {
        group: {"size": len(names), "drifted": [n for n in names if n in drifted]}
        for group, names in drift_config["groups"].items()
    }
    return {
        "features": features,
        "summary": {
            "status": status, "tested": len(features), "drifted_count": len(drifted),
            "drifted_features": drifted, "groups": groups,
            "rule": f"ALERT si au moins {minimum} variables dérivent ; une seule : WATCH",
            "decision": drift_config["statuses"][status],
        },
    }


def conclusion(week_1: dict, week_2: dict) -> str:
    s1, s2 = week_1["summary"], week_2["summary"]
    affected = [g for g, v in s2["groups"].items() if v["drifted"]]
    text = (f"Contrôle négatif (week_1) : {s1['status']} ({s1['drifted_count']}/{s1['tested']} variables). "
            f"Scénario incident (week_2) : {s2['status']} ({s2['drifted_count']}/{s2['tested']} variables : "
            f"{', '.join(s2['drifted_features']) or 'aucune'}).")
    if s1["status"] != "ALERT" and s2["status"] == "ALERT":
        text += (" La détection distingue bien les deux situations ; l'incident se concentre sur : "
                 f"{', '.join(affected)}.")
    elif s1["status"] == "ALERT":
        text += " Alerte déjà levée sur le contrôle négatif : seuils à revoir (fausse alerte)."
    else:
        text += " Aucune alerte levée sur le scénario incident : seuils à revoir (dérive manquée)."
    return text + (" Une dérive des entrées ne prouve pas une baisse de performance : "
                   "les labels de la semaine 2 doivent être mesurés avant toute décision sur le modèle.")


def main() -> None:
    config = load_config()
    drift_config = config["drift"]
    reference_path = Path(drift_config["reference"])
    reference = pd.read_csv(reference_path)
    base = {
        "owner": config["owner"], "review_frequency": config["review_frequency"],
        "config_sha256": sha256_file(CONFIG),
        "reference": {"path": str(reference_path), "rows": len(reference),
                      "sha256": sha256_file(reference_path)},
    }
    folder = journal.monitoring_dir()
    folder.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, path in drift_config["batches"].items():
        batch = pd.read_csv(path)
        reports[name] = {"timestamp": journal.now_iso(), "batch": name, "source": path,
                         "batch_rows": len(batch), **base, **evaluate(reference, batch, drift_config)}
        (folder / f"drift_report_{name}.json").write_text(
            json.dumps(reports[name], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    w1, w2 = reports["week_1"], reports["week_2"]
    comparison = [
        {"feature": a["feature"], "type": a["type"], "measure": a["measure"], "threshold": a["threshold"],
         "week_1": a["value"], "week_2": b["value"], "week_1_drifted": a["drifted"],
         "week_2_drifted": b["drifted"]}
        for a, b in zip(w1["features"], w2["features"], strict=True)
    ]
    summary = {"timestamp": journal.now_iso(), **base,
               "negative_control": {"batch": "week_1", **w1["summary"]},
               "incident": {"batch": "week_2", **w2["summary"]},
               "comparison": comparison, "conclusion": conclusion(w1, w2)}
    (folder / "drift_report.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in ("week_1", "week_2"):
        s = reports[name]["summary"]
        print(f"[{name}] {s['status']} : {s['drifted_count']}/{s['tested']} variables en dérive "
              f"{s['drifted_features']}")
    print("Détail (PSI ou écart de fréquence, seuil entre parenthèses) :")
    for row in comparison:
        mark = "DÉRIVE" if row["week_2_drifted"] else "  ok  "
        print(f"  {mark} {row['feature']:<10} week_1 {row['week_1']:>7.4f} | week_2 {row['week_2']:>7.4f}"
              f" ({row['threshold']})")
    print(summary["conclusion"])


if __name__ == "__main__":
    main()
