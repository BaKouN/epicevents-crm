# make check : tout ce qui doit être vert avant un commit.
CORE = epicevents/auth/*,epicevents/controllers/*,epicevents/validators.py,epicevents/monitoring.py

.PHONY: check test lint coverage-core

check: lint test coverage-core

lint:
	flake8

test:
	pytest -q --cov --cov-report=term-missing

coverage-core:
	@echo "Cœur de sécurité : 100 % exigé"
	coverage report --include="$(CORE)" --fail-under=100 --no-skip-covered
