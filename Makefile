PYTHON ?= python
COMPOSE ?= docker compose
export PYTHONPATH := src

.PHONY: ingest test eval calibrate serve mcp load-test db-up db-down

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

calibrate:
	$(PYTHON) -m eval.calibrate_abstention

serve: db-up
	$(PYTHON) -m uvicorn production_rag.api:app --reload

mcp: db-up
	$(PYTHON) -m production_rag.mcp_server.server

load-test:
	$(PYTHON) -m eval.load_test
