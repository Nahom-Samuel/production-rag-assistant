PYTHON ?= python
COMPOSE ?= docker compose
export PYTHONPATH := src

.PHONY: ingest test eval serve db-up db-down

db-up:
	$(COMPOSE) up -d --wait db

db-down:
	$(COMPOSE) down

ingest: db-up
	$(PYTHON) -m production_rag.ingestion

test:
	$(PYTHON) -m pytest

eval:
	$(PYTHON) -m eval.run_eval

serve: db-up
	$(PYTHON) -m uvicorn production_rag.api:app --reload
