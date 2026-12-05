.PHONY: install doctor test lint mlflow-server data fit-proof train snapshot compare clean candidates pipeline baseline gate-candidates scenario-accept scenario-reject register-initial serve openapi demo-predict demo-422 bundle bundle-reference docker-build docker-run docker-stop docker-smoke check-handoff-p1

install:
	uv sync --locked

doctor:
	@git --version
	@uv --version
	uv run --locked python scripts/doctor.py

test:
	uv run --locked pytest -q

lint:
	uv run --locked ruff check .

mlflow-server:
	uv run --locked mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db

data:
	uv run --locked python scripts/prepare_source.py
	uv run --locked python scripts/make_datasets.py
	uv run --locked python scripts/make_invalid.py
	uv run --locked python scripts/data_profile.py

fit-proof:
	uv run --locked python -m credit_risk_ml.modeling.run --fit-proof

train:
	uv run --locked python -m credit_risk_ml.modeling.run --candidate A

snapshot:
	uv run --locked python scripts/snapshot.py reports/snapshots/$(LABEL)

compare:
	uv run --locked python scripts/compare_runs.py

clean:
	rm -rf models

candidates:
	for c in A B C; do \
	  uv run --locked python -m credit_risk_ml.modeling.run --candidate $$c && \
	  uv run --locked python scripts/snapshot.py candidates/$$c || exit 1; \
	done

pipeline: test
	uv run --locked dvc repro

baseline:
	uv run --locked python -m scripts.baseline

gate-candidates:
	for c in A B C; do \
	  uv run --locked python -m credit_risk_ml.modeling.quality_gate --report-only \
	    --metrics candidates/$$c/metrics.json --model candidates/$$c/model.joblib \
	    --out candidates/$$c/quality_gate_decision.json || exit 1; \
	done

scenario-accept:
	uv run --locked python scripts/save_scenario.py accept

scenario-reject:
	uv run --locked python scripts/save_scenario.py reject

register-initial:
	uv run --locked python -m credit_risk_ml.registry.register_initial

serve:
	uv run --locked uvicorn credit_risk_ml.api.app:app --host 127.0.0.1 --port 8000

openapi:
	uv run --locked python -m scripts.export_openapi

demo-predict:
	curl -i -s -X POST http://127.0.0.1:8000/predict \
	  -H 'Content-Type: application/json' -d @contracts/example_request.json
	@echo

demo-422:
	curl -i -s -X POST http://127.0.0.1:8000/predict \
	  -H 'Content-Type: application/json' -d '{"champ_inconnu": 1}'
	@echo

bundle:
	uv run --locked python -m credit_risk_ml.registry.bundle champion

bundle-reference:
	uv run --locked python -m credit_risk_ml.registry.bundle reference

docker-build:
	@test -f serving/bundle/manifest.json || { echo "lancez 'make bundle' d'abord"; exit 1; }
	docker build -t credit-default-api:local .

docker-run:
	docker run -d --rm --name credit-api -p 127.0.0.1:8000:8000 credit-default-api:local

docker-stop:
	docker stop credit-api

docker-smoke:
	bash scripts/smoke.sh

check-handoff-p1:
	uv run --locked python scripts/check_handoff.py

CANDIDATE ?= A
ALIAS ?= champion

register:
	uv run --locked python -m credit_risk_ml.registry.register $(CANDIDATE) --alias $(ALIAS)

SCENARIO ?=
export RELEASE_SCENARIO = $(SCENARIO)
APPROVER ?=
REASON ?=
TO ?=

select:
	uv run --locked python -m credit_risk_ml.registry.selection

promote:
	uv run --locked python -m credit_risk_ml.registry.promotion --approved-by "$(APPROVER)"

rollback:
	uv run --locked python -m credit_risk_ml.registry.rollback --reason "$(REASON)" --approved-by "$(APPROVER)" $(if $(TO),--to $(TO),)

release-manifest:
	uv run --locked python -m credit_risk_ml.registry.manifest

URL ?= http://127.0.0.1:8000

verify-release:
	uv run --locked python -m credit_risk_ml.registry.verify --url $(URL)

SIM_N ?= 500

simulate-stable:
	uv run --locked python -m scripts.simulate_traffic --scenario stable --url $(URL) --n $(SIM_N)

simulate-degraded:
	uv run --locked python -m scripts.simulate_traffic --scenario degraded --url $(URL) --n $(SIM_N)

operational-metrics:
	uv run --locked python -m credit_risk_ml.monitoring.operational --scenario $(SCENARIO)

-include observability/observability.mk

monitor:
	uv run --locked python -m credit_risk_ml.monitoring.drift

performance-week2:
	uv run --locked python -m credit_risk_ml.monitoring.performance

action:
	uv run --locked python -m credit_risk_ml.monitoring.action

-include retraining.mk

-include demo.mk
