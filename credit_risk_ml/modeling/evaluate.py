"""Métriques, coût métier et choix du seuil."""

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def metrics_at(y_true, proba, threshold: float, costs: dict) -> dict:
    pred = (np.asarray(proba) >= threshold).astype(int)
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(y_true, pred, labels=[0, 1]).ravel())
    cost = fn * costs["false_negative"] + fp * costs["false_positive"]
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, pred)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "cost_per_client": cost / len(pred),
    }


def select_threshold(y_val, proba_val, costs: dict, step: float) -> float:
    """Seuil de coût minimal, choisi sur la validation (jamais sur le test)."""
    grid = np.round(np.arange(step, 1.0, step), 4)
    values = [metrics_at(y_val, proba_val, t, costs)["cost_per_client"] for t in grid]
    return float(grid[int(np.argmin(values))])


def evaluate(pipeline, splits, config: dict) -> tuple[dict, np.ndarray]:
    costs = config["business_costs"]
    proba_val = pipeline.predict_proba(splits.x_val)[:, 1]
    threshold = select_threshold(
        splits.y_val, proba_val, costs, config["threshold_selection"]["step"]
    )
    proba = pipeline.predict_proba(splits.x_test)[:, 1]
    reference = config["decision_threshold"]
    result = {
        "rows": {
            "train": len(splits.x_train),
            "validation": len(splits.x_val),
            "test": len(splits.x_test),
        },
        "positive_rate_test": float(splits.y_test.mean()),
        "selected_threshold": threshold,
        "validation": metrics_at(splits.y_val, proba_val, threshold, costs),
        "test": metrics_at(splits.y_test, proba, threshold, costs),
        "test_reference_threshold": metrics_at(splits.y_test, proba, reference, costs),
        "test_baseline_no_default": metrics_at(splits.y_test, np.zeros(len(proba)), 0.5, costs),
        "test_roc_auc": float(roc_auc_score(splits.y_test, proba)),
        "test_average_precision": float(average_precision_score(splits.y_test, proba)),
        # analyse exploratoire : ne sert jamais à choisir le seuil
        "test_threshold_analysis": [
            metrics_at(splits.y_test, proba, t, costs) for t in config["analysis_thresholds"]
        ],
    }
    return result, proba
