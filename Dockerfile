FROM python:3.13-slim AS requirements
RUN pip install --no-cache-dir uv==0.13.10
WORKDIR /build
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project -o requirements.txt

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MODEL_DIR=/app/serving/bundle
WORKDIR /app

# couche des dépendances (reconstruite seulement si uv.lock change)
COPY --from=requirements /build/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# couche du code et du modèle
COPY credit_risk_ml ./credit_risk_ml
COPY serving/bundle ./serving/bundle

RUN useradd --system --uid 10001 appuser
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=3 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health')"]
CMD ["uvicorn", "credit_risk_ml.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
