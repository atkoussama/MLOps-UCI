#!/usr/bin/env bash
# Démarre le conteneur, teste les 4 endpoints, le supprime même en cas d'échec.
set -euo pipefail
IMAGE="${IMAGE:-credit-default-api:local}"
PORT="${PORT:-8001}"
NAME="credit-smoke"
URL="http://127.0.0.1:${PORT}"

cleanup() {
  status=$?
  if [ "$status" -ne 0 ]; then docker logs "$NAME" || true; fi
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  exit "$status"
}
trap cleanup EXIT

docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --name "$NAME" -p "127.0.0.1:${PORT}:8000" "$IMAGE" >/dev/null

for _ in $(seq 1 60); do
  if curl -fs "$URL/health" >/dev/null; then break; fi
  sleep 1
done

echo "== /health";     curl -fsS "$URL/health"; echo
echo "== /model-info"; curl -fsS "$URL/model-info"; echo
echo "== /predict";    curl -fsS -H 'Content-Type: application/json' \
  -d @contracts/example_request.json "$URL/predict"; echo
echo "== /metrics";    curl -fsS "$URL/metrics" | grep '^model_loaded 1'
echo "== utilisateur : $(docker exec "$NAME" id -un)"
echo "OK : smoke test réussi"
