# Commandes de la stack d'observabilité (incluses par le Makefile).
OBS = docker compose -f observability/docker-compose.yml --env-file observability/.env

observability-config:
	uv run --locked python -m scripts.gen_observability

observability-up:
	@docker image inspect credit-default-api:local >/dev/null 2>&1 || { echo "Image absente : lancez make bundle puis make docker-build"; exit 1; }
	@test -f observability/.env || { printf 'GRAFANA_ADMIN_PASSWORD=%s\n' "$$(uv run --locked python -c 'import secrets; print(secrets.token_hex(12))')" > observability/.env; echo "observability/.env créé (mot de passe Grafana aléatoire, non versionné)"; }
	$(OBS) up -d
	@echo "Prometheus : http://127.0.0.1:9090 | Grafana : http://127.0.0.1:3000 | API : http://127.0.0.1:8001"

observability-down:
	$(OBS) down

observability-check:
	uv run --locked python -m scripts.check_observability
