# Boucle de ré-entraînement (incluse par le Makefile).
feedback-split:
	uv run --locked python -m scripts.feedback_split

retrain:
	uv run --locked python -m credit_risk_ml.retraining.retrain
	uv run --locked python -m credit_risk_ml.modeling.quality_gate --report-only --metrics candidates/D/metrics.json --model candidates/D/model.joblib --out candidates/D/quality_gate_decision.json

retraining-result:
	uv run --locked python -m credit_risk_ml.retraining.holdout
