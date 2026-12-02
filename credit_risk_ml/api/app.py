"""API de prédiction du risque de défaut."""

import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from starlette.exceptions import HTTPException

from credit_risk_ml.api.model import load_model
from credit_risk_ml.api.schemas import (
    ClientFeatures,
    ErrorBody,
    Health,
    ModelIdentity,
    ModelInfo,
    Prediction,
)
from credit_risk_ml.monitoring import journal
from credit_risk_ml.registry.common import ALIAS, MODEL_NAME

logger = logging.getLogger("credit_risk_ml.api")
REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def log_prediction(request_id: str, features: dict, result: Prediction) -> None:
    """Journal des prédictions (JSON Lines) : voir credit_risk_ml.monitoring.journal."""
    journal.log_prediction(request_id, features, result)


def error(status: int, code: str, message: str, details: list | None = None) -> JSONResponse:
    body = ErrorBody(code=code, message=message, details=details or [])
    return JSONResponse(status_code=status, content=body.model_dump())


def create_app(loader=load_model) -> FastAPI:
    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total", "Requêtes HTTP", ["method", "path", "status"], registry=registry
    )
    latency = Histogram(
        "http_request_duration_seconds", "Latence des requêtes", ["path"], registry=registry
    )
    predictions = Counter(
        "predictions_total", "Prédictions rendues", ["prediction"], registry=registry
    )
    loaded = Gauge("model_loaded", "1 si le modèle est chargé", registry=registry)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            app.state.model = loader()
            loaded.set(1)
        except Exception:
            logger.exception("Modèle non chargé : /health répondra 503")
            app.state.model = None
            loaded.set(0)
        yield

    app = FastAPI(title="Risque de défaut de paiement", version="1.0.0", lifespan=lifespan)
    app.state.model = None

    @app.middleware("http")
    async def observe(request: Request, call_next):
        received = request.headers.get("X-Request-ID", "")
        request_id = received if REQUEST_ID.match(received) else uuid.uuid4().hex
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Erreur interne (request_id=%s)", request_id)
            response = error(500, "internal_error", "Erreur interne")
        route = request.scope.get("route")
        path = getattr(route, "path", "unmatched")
        elapsed = time.perf_counter() - start
        latency.labels(path).observe(elapsed)
        journal.log_http_event(request_id, request.method, path, response.status_code, elapsed * 1000)
        requests_total.labels(request.method, path, str(response.status_code)).inc()
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in e["loc"]), "type": e["type"], "message": e["msg"]}
            for e in exc.errors()
        ]
        return error(422, "invalid_input", "Entrée refusée", details)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return error(exc.status_code, "http_error", str(exc.detail))

    router = APIRouter()
    unavailable = {503: {"model": ErrorBody}}

    @router.get("/health", response_model=Health, responses=unavailable)
    def health(request: Request):
        if request.app.state.model is None:
            return error(503, "model_unavailable", "Aucun modèle chargé")
        return Health(status="ok")

    @router.get("/model-info", response_model=ModelInfo, responses=unavailable)
    def model_info(request: Request):
        model = request.app.state.model
        if model is None:
            return error(503, "model_unavailable", "Aucun modèle chargé")
        return ModelInfo(
            name=MODEL_NAME,
            alias=ALIAS,
            version=model.version,
            run_id=model.tags["run_id"],
            data_sha256=model.tags["data_sha256"],
            gate_decision=model.tags["gate_decision"],
            decision_threshold=model.threshold,
        )

    @router.post(
        "/predict",
        response_model=Prediction,
        responses={422: {"model": ErrorBody}, **unavailable},
    )
    def predict(client: ClientFeatures, request: Request):
        model = request.app.state.model
        if model is None:
            return error(503, "model_unavailable", "Aucun modèle chargé")
        features = client.model_dump(exclude={"row_id"})
        probability = model.probability(features)
        result = Prediction(
            row_id=client.row_id,
            prediction=int(probability >= model.threshold),
            probability=probability,
            threshold=model.threshold,
            model=ModelIdentity(name=MODEL_NAME, alias=ALIAS, version=model.version),
        )
        predictions.labels(str(result.prediction)).inc()
        log_prediction(request.state.request_id, features, result)
        return result

    @router.get("/metrics", response_class=Response)
    def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    app.include_router(router)
    app.include_router(router, prefix="/v1")
    return app


app = create_app()
