"""Journaux de supervision au format JSON Lines (une ligne = un événement).

  - predictions.jsonl : une ligne par prédiction réussie (jamais pour une entrée refusée en 422) ;
  - http_events.jsonl : une ligne par requête (statut, latence, entrée valide ou non) ;
  - runs.jsonl        : une ligne par simulation de trafic (scénario, fenêtre de temps).

Le dossier se règle avec la variable MONITORING_DIR (défaut : reports/monitoring) ;
MONITORING_DISABLED=1 désactive l'écriture. Une panne d'écriture ne casse jamais le service.
"""

import json
import logging
import os
import threading
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger("credit_risk_ml.monitoring")
LOCK = threading.Lock()

PREDICTIONS = "predictions.jsonl"
HTTP_EVENTS = "http_events.jsonl"
RUNS = "runs.jsonl"
HTTP_SKIP = frozenset({  # sondes et vérifications : du bruit pour les statistiques
    "/metrics", "/health", "/model-info", "/v1/metrics", "/v1/health", "/v1/model-info",
})


def monitoring_dir() -> Path:
    return Path(os.environ.get("MONITORING_DIR", "reports/monitoring"))


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def append(name: str, record: dict) -> bool:
    """Ajoute une ligne au journal ; renvoie False (sans lever) si l'écriture est impossible."""
    if os.environ.get("MONITORING_DISABLED") == "1":
        return False
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    try:
        folder = monitoring_dir()
        folder.mkdir(parents=True, exist_ok=True)
        with LOCK, (folder / name).open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        logger.warning("Journal %s inaccessible : événement ignoré", name, exc_info=True)
        return False
    return True


def read(name: str, folder: Path | None = None) -> list[dict]:
    path = (folder or monitoring_dir()) / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def log_prediction(request_id: str, features: dict, result) -> bool:
    return append(
        PREDICTIONS,
        {
            "timestamp": now_iso(),
            "request_id": request_id,
            "row_id": result.row_id,
            "model_version": result.model.version,
            "features": features,
            "prediction": result.prediction,
            "probability": round(result.probability, 6),
            "threshold": result.threshold,
        },
    )


def log_http_event(request_id: str, method: str, path: str, status: int, latency_ms: float) -> bool:
    if path in HTTP_SKIP:
        return False
    return append(
        HTTP_EVENTS,
        {
            "timestamp": now_iso(),
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status,
            "latency_ms": round(latency_ms, 2),
            "input_valid": status != 422,
        },
    )
