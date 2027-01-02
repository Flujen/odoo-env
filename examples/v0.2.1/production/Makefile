# The commands of the environment. "make" alone lists them.
export ENV_NAME := production
export ODOO_VERSION := 19.0
RUN := PYTHONPATH=src python3 -m odoo_env.main.production

.PHONY: help init up stop down logs odoo db backup restore

help:
	@echo "  make init         Create production, the first time"
	@echo "  make up           Start it"
	@echo "  make stop         Stop it"
	@echo "  make down         Stop it and remove its containers. The data stays"
	@echo "  make logs         See the log. Only one: make logs odoo, make logs db"
	@echo "  make backup       Save the data and the code that runs"
	@echo "  make restore      Choose a backup and go back to it"

init:
	@$(RUN) init

up:
	@$(RUN) up

stop:
	@$(RUN) stop

down:
	@$(RUN) down

backup:
	@$(RUN) backup

restore:
	@$(RUN) restore

logs:
	docker compose logs --follow $(filter odoo db,$(MAKECMDGOALS))

# The words after "make logs"
odoo db: logs
	@:
