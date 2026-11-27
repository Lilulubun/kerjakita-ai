.PHONY: dev migrate seed analyze check clean

dev:
	uvicorn app.main:app --reload --port 8000

migrate:
	python -m migrations.migrate

seed:
	python -m app.services.seed

analyze:
	python -m app.services.analyze

check:
	python -m pytest -q

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
