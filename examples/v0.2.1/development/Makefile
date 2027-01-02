# The commands of the environment. "make" alone lists them.
export ENV_NAME := development
export ODOO_VERSION := 19.0
RUN := PYTHONPATH=src python3 -m odoo_env.main.development

.PHONY: help init up stop down logs odoo db

help:
	@echo "  make init         Prepare it, and again to bring new code"
	@echo "  make up           Start it"
	@echo "  make stop         Stop it"
	@echo "  make down         Stop it and remove its containers. The data stays"
	@echo "  make logs         See the log. Only one: make logs odoo, make logs db"

init:
	@$(RUN) init

up:
	@test -f compose.override.yaml || { echo "ERROR: Run make init first."; exit 1; }
	docker compose up --detach

stop:
	docker compose stop

down:
	docker compose down

logs:
	docker compose logs --follow $(filter odoo db,$(MAKECMDGOALS))

# The words after "make logs"
odoo db: logs
	@:
