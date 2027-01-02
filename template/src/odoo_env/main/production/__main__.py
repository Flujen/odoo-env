"""The commands of production. They are called with make."""

from __future__ import annotations

import argparse
from pathlib import Path

from odoo_env.main.command_line import execute
from odoo_env.main.config import read_config
from odoo_env.main.production.compose_modules import Production
from odoo_env.modules.backups.infrastructure.texts import TEXTS as BACKUPS
from odoo_env.modules.deployments.infrastructure.texts import TEXTS as DEPLOYMENTS
from odoo_env.platform.lock import only_one

TEXTS = {
    **BACKUPS,
    **DEPLOYMENTS,
    "PASSWORD_LOST": "DB_PASSWORD is missing in .env, and the database only opens with the one it "
                     "had. Nothing was changed. Write it there again: if production is running, "
                     "this shows it: docker compose exec db printenv POSTGRES_PASSWORD",
    "BUSY": "Another command is working in production. Nothing was changed.",
}


def run() -> None:
    parser = argparse.ArgumentParser(prog="make", description=__doc__)
    parser.add_argument("command", choices=("init", "up", "stop", "down", "backup", "restore"))
    command = parser.parse_args().command
    config = read_config(Path.cwd())
    with only_one(config.root / ".lock"):
        production = Production(config)
        if command in ("stop", "down"):
            # Docker does it all. It is here so that it waits for no backup to be working
            production.compose(command)
            print("Production is stopped. Start it with make up")
        else:
            production.prepare()
            getattr(production, command).run()


if __name__ == "__main__":
    execute(run, TEXTS, "Each command is done or undone as a whole.")
