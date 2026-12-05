# Démonstration de soutenance et contrôles de dossier (inclus par le Makefile).
demo:
	uv run --locked python -m scripts.demo

incident-docs:
	uv run --locked python -m scripts.gen_incident_docs

check-captures:
	uv run --locked python -m scripts.check_captures
