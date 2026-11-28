.PHONY: dev migrate seed analyze retention check clean db-local smoke

dev:
	uvicorn app.main:app --reload --port 8000

migrate:
	python -m migrations.migrate

seed:
	python -m app.services.seed

analyze:
	python -m app.services.analyze

# Hapus percakapan lebih tua dari 90 hari (default modul). Argumen bebas: make retention ARGS=30
retention:
	python -m app.jobs.retention $(ARGS)

check:
	python -m pytest -q

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

# DB lokal sudah jalan di port 5433 (Postgres 18, trust). Compose tetap 16.
db-local:
	@echo "DATABASE_URL=postgresql://bubunnn@127.0.0.1:5433/kerjakita"
	@pg_isready -h 127.0.0.1 -p 5433 -U bubunnn || echo "DB lokal belum jalan (lihat docs/DEPLOY.md)"

smoke:
	BASE_URL=$${BASE_URL:-http://127.0.0.1:8000} ./scripts/smoke.sh
