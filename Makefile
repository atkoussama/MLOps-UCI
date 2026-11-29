.PHONY: install doctor test lint mlflow-server data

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
