# make check : tout ce qui doit être vert avant un commit.
CORE = epicevents/auth/*,epicevents/controllers/*,epicevents/validators.py,epicevents/monitoring.py

.PHONY: check test lint coverage-core test-postgres

check: lint test coverage-core

lint:
	flake8

test:
	pytest -q --cov --cov-report=term-missing

coverage-core:
	@echo "Cœur de sécurité : 100 % exigé"
	coverage report --include="$(CORE)" --fail-under=100 --no-skip-covered

# Toute la suite sur PostgreSQL (docker compose up -d d'abord ; POSTGRES_PASSWORD lu dans .env).
test-postgres:
	TEST_DATABASE_URL="postgresql+psycopg://epicevents:$$(grep '^POSTGRES_PASSWORD=' .env | cut -d= -f2-)@localhost:5432/epicevents" pytest -q
